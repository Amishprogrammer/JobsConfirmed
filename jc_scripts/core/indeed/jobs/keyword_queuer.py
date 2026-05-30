"""
Keyword Batch Queuer for Indeed Scraper
========================================

Queues all keywords from keyword-college relations into the Indeed scraper queue.
Uses the new rabbitmq.RabbitPublisher instead of old queue_helpers.

Usage:
    python queue_keywords.py
    
    # Or from another script:
    from queue_keywords import queue_all_keywords
    queue_all_keywords()
"""

from jc_scripts.core.db import get_jc_collection, upsert
from jc_scripts.core.logger import log
from jc_scripts.core.linkedin.helpers.queue_helpers import RabbitPublisher
from jc_scripts.core.debug import new_run as _new_run, is_enabled as _debug_enabled, debug_event

# ========================
# Database Collections
# ========================
jc_keywords = get_jc_collection('jobsconfirmed', 'keywords')
jc_keyword_college = get_jc_collection('jobsconfirmed', 'keywordcollegerelations')


# ========================
# Publisher Functions
# ========================

def queue_all_keywords(dry_run=False):
    """
    Queue all keywords from keyword-college relations into the Indeed scraper queue.
    
    Args:
        dry_run (bool): If True, only show what would be queued without actually queuing.
    
    Returns:
        dict: Statistics about the queuing operation.
    """
    log.info("=" * 80)
    log.info("Starting Keyword Batch Queuer for Indeed Scraper")
    log.info("=" * 80)
    
    try:
        # Initialize publisher
        publisher = RabbitPublisher()
        
        # Get current queue status
        log.info("[*] Checking queue status...")
        try:
            queue_info = publisher.get_queue_info('indeed_scraper_queue')
            if queue_info:
                consumer_count = queue_info.get('consumer_count', 0)
                message_count = queue_info.get('message_count', 0)
                log.info(f"    Queue consumers: {consumer_count}")
                log.info(f"    Current messages: {message_count}")
            else:
                log.warning("    Could not retrieve queue info")
                message_count = 0
        except Exception as e:
            log.warning(f"Error getting queue info: {e}")
            message_count = 0
        
        # Collect keywords from college relations
        log.info("[*] Collecting keywords from keyword-college relations...")
        
        keywords_to_queue = []
        queued_count = 0
        skipped_count = 0
        error_count = 0
        
        # Iterate through college-keyword relations
        college_relations = list(jc_keyword_college.find())
        log.info(f"    Found {len(college_relations)} keyword-college relations")
        
        for relation in college_relations:
            try:
                keyword_id = relation.get('keyword')
                
                # Get the keyword document
                keyword_doc = jc_keywords.find_one({'_id': keyword_id})
                
                if not keyword_doc:
                    log.warning(f"    ⚠ Keyword ID {keyword_id} not found in keywords collection")
                    skipped_count += 1
                    continue
                
                keyword_text = keyword_doc.get('keyword', 'unknown')
                
                # Reset the page counter for this keyword
                upsert(
                    jc_keywords,
                    {'_id': keyword_id},
                    {
                        'keyword': keyword_text,
                        'indeed_page': 0,
                        'updated_at': __import__('datetime').datetime.utcnow()
                    }
                )
                
                # Prepare message
                message = {'keyword': keyword_text}
                keywords_to_queue.append((keyword_text, message))
                
            except Exception as e:
                log.error(f"    ❌ Error processing relation: {e}")
                error_count += 1
                continue
        
        # Queue all keywords
        log.info(f"[*] Queuing {len(keywords_to_queue)} keywords...")
        
        for keyword_text, message in keywords_to_queue:
            try:
                if dry_run:
                    log.info(f"    [DRY RUN] Would queue: {keyword_text}")
                    queued_count += 1  # for accurate summary
                else:
                    publisher.queue_message(
                        queue_name='indeed_scraper_queue',
                        message=message,
                        json_dumps=True,
                        declare_queue=True
                    )
                    queued_count += 1
                    message_count += 1
                    log.info(f"    ✅ Queued: {keyword_text}")

            except Exception as e:
                log.error(f"    ❌ Failed to queue '{keyword_text}': {e}")
                error_count += 1
        
        # Final summary
        log.info("=" * 80)
        log.info("Keyword Batch Queuer - Summary")
        log.info("=" * 80)
        
        stats = {
            'total_relations': len(college_relations),
            'queued': queued_count,
            'skipped': skipped_count,
            'errors': error_count,
            'total_in_queue': message_count,
            'dry_run': dry_run
        }
        
        log.info(f"Total keyword-college relations: {stats['total_relations']}")
        log.info(f"Successfully queued: {stats['queued']}")
        log.info(f"Skipped (not found): {stats['skipped']}")
        log.info(f"Errors: {stats['errors']}")
        log.info(f"Total messages in queue: {stats['total_in_queue']}")
        
        if dry_run:
            log.info("[*] This was a DRY RUN - no messages were actually queued")
        
        log.info("=" * 80)
        
        return stats
        
    except Exception as e:
        log.error(f"Critical error in queue_all_keywords: {e}", exc_info=True)
        return {
            'error': str(e),
            'queued': 0
        }


def queue_single_keyword(keyword_text):
    """
    Queue a single keyword for scraping.
    
    Args:
        keyword_text (str): The keyword to queue
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        log.info(f"Queuing single keyword: {keyword_text}")
        
        # Get or create keyword
        keyword_doc = jc_keywords.find_one({'keyword': keyword_text})
        
        if not keyword_doc:
            log.warning(f"Keyword '{keyword_text}' not found. Creating it...")
            from jc_scripts.core.db import safe_insert
            keyword_doc = safe_insert(
                jc_keywords,
                {'keyword': keyword_text},
                {
                    'keyword': keyword_text,
                    'indeed_page': 0,
                    'created_at': __import__('datetime').datetime.utcnow()
                }
            )
        
        # Reset page counter
        upsert(
            jc_keywords,
            {'keyword': keyword_text},
            {'indeed_page': 0}
        )
        
        # Queue it
        publisher = RabbitPublisher()
        publisher.queue_message(
            queue_name='indeed_scraper_queue',
            message={'keyword': keyword_text},
            json_dumps=True,
            declare_queue=True
        )
        
        log.info(f"✅ Successfully queued: {keyword_text}")
        return True
        
    except Exception as e:
        log.error(f"❌ Failed to queue '{keyword_text}': {e}")
        return False


def get_queue_status():
    """
    Get current status of the Indeed scraper queue.
    
    Returns:
        dict: Queue status information
    """
    try:
        publisher = RabbitPublisher()
        queue_info = publisher.get_queue_info('indeed_scraper_queue')
        
        if queue_info:
            log.info("=" * 80)
            log.info("Indeed Scraper Queue Status")
            log.info("=" * 80)
            log.info(f"Messages in queue: {queue_info.get('message_count', 'unknown')}")
            log.info(f"Active consumers: {queue_info.get('consumer_count', 'unknown')}")
            log.info("=" * 80)
            return queue_info
        else:
            log.warning("Could not retrieve queue status")
            return {}
            
    except Exception as e:
        log.error(f"Error getting queue status: {e}")
        return {}


# ========================
# Command Line Interface
# ========================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Queue keywords for Indeed scraper"
    )
    parser.add_argument(
        '--all',
        action='store_true',
        help='Queue all keywords from keyword-college relations'
    )
    parser.add_argument(
        '--keyword',
        type=str,
        help='Queue a single keyword'
    )
    parser.add_argument(
        '--status',
        action='store_true',
        help='Show queue status'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be queued without actually queuing (used with --all)'
    )
    
    args = parser.parse_args()
    
    # Default to --all if no arguments
    if not (args.all or args.keyword or args.status):
        args.all = True
    
    if args.status:
        get_queue_status()
    
    elif args.keyword:
        queue_single_keyword(args.keyword)
    
    elif args.all:
        queue_all_keywords(dry_run=args.dry_run)