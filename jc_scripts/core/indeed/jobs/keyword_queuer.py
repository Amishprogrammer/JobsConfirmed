from jc_scripts.core.indeed.queue_helpers import publish_to_queue, get_queue_info, get_queue_message_count
from jc_scripts.core.db import get_jc_collection, safe_insert, upsert

jc_keywords = get_jc_collection('jobsconfirmed', 'keywords')
jc_keyword_college = get_jc_collection('jobsconfirmed', 'keywordcollegerelations')
info = get_queue_info('indeed_scraper_queue')
count = get_queue_message_count('indeed_scraper_queue')
for key in jc_keyword_college.find():
    keyword = jc_keywords.find_one({'_id': key.get('keyword')})
    if keyword:
        upsert(jc_keywords, {'keyword': keyword.get('keyword')}, {'keyword': keyword.get('keyword'), 'indeed_page':0})
        count += 1
        publish_to_queue('indeed_scraper_queue',  {'keyword': keyword.get('keyword')})
        print(count, keyword.get('keyword'))
print("Total queued: ", count)