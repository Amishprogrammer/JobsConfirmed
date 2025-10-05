import pytz
import time
import re
import requests
from bs4 import BeautifulSoup
import base64
import urllib3
import urllib.request
import urllib.parse
import urllib.error
from urllib.parse import urlencode
from bson import json_util as json
from datetime import datetime, timedelta
import random


from jc_scripts.core.logger import log

USER_AGENT = "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:118.0) Gecko/20100101 Firefox/118.0"

USER_AGENT_LIST = [
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:118.0) Gecko/20100101 Firefox/118.0",
    # Chrome on Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    # Firefox on Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:118.0) Gecko/20100101 Firefox/118.0",
    # Safari on macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    # Edge on Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/128.0.0.0",
    # Chrome on Linux
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    # Firefox on macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:118.0) Gecko/20100101 Firefox/118.0",
]

def get_random_user_agent():
    """Returns a random User-Agent string from the predefined list."""
    return random.choice(USER_AGENT_LIST)

def get_session_with_retries(retries=5, backoff_factor=0.2, session=None, method_whitelist=False):
    """ Create and return a requests session with automatic retries.
        Note: The session will retry on DEFAULT_METHOD_WHITELIST verbs by default.
        If you think that a request may not be idempotent, either don't use
        retries or send a set of whitelisted verbs in `method_whitelist`.
        By default DEFAULT_METHOD_WHITELIST = [DELETE, GET, HEAD, OPTIONS, PUT, TRACE]
    """
    session = session or requests.Session()
    retry = requests.packages.urllib3.util.retry.Retry(
        total=retries,
        read=retries,
        connect=retries,
        backoff_factor=backoff_factor,
        method_whitelist=method_whitelist
    )
    adapter = requests.adapters.HTTPAdapter(max_retries=retry)
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    return session

# urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)




def session_get_response(
    forum_dir, session, url, log, headers, tout,
    data=None, json_response=None, params=None,
    stream=None, https=True, send_response_headers=False, err={}, rate = 0
):
    data_to_update = {}
    content_type = ''
    content_to_return = {} if json_response else b'' 
    
    # Calculate and apply the base rate limit delay
    if rate > 0:
        rate = rate * random.randint(1,2) * 0.01
        delay_seconds = 1.0 / rate 
        log.info(f"Applying rate limit: {rate} req/s. Delaying for {delay_seconds:.2f} seconds.")
        time.sleep(delay_seconds)
    if data:
        data_to_update['data'] = data
    elif params:
        data_to_update['params'] = params

    if stream:
        data_to_update['stream'] = True
    data_to_update['verify'] = False 
    try:
        start_time = datetime.now(pytz.timezone('Asia/Kolkata'))
        log.info(f"Request started at {start_time}")
        
        response = session.get(url, headers=headers, **data_to_update, timeout=tout)
        
        status_code = response.status_code
        log.info(f"Response Status: {status_code}")
        content_type = response.headers.get('Content-Type', response.headers.get('content-type', ''))
        
        # --- NEW: Handle 429 (Too Many Requests) ---
        if status_code == 429:
            # Sleep for a mandatory 65 seconds (more than 60)
            sleep_time = 65
            log.warning(f"{url} hit 429 (Too Many Requests). Sleeping for {sleep_time} seconds to cool down.")
            time.sleep(sleep_time)
            # After sleeping, you might want to retry the request, 
            # but for this function's scope, we'll let it raise an exception 
            # below if it still can't proceed, or return an error state.
            
        log.info(f"{url} hit finished at {datetime.now(pytz.timezone('Asia/Kolkata'))} (Started: {start_time})")

        # Handle other specific status codes without raising an exception
        if status_code == 403:
            log.warning(f"{url} hit blocked (403 Forbidden).")
        
        if status_code == 404:
            return (response.content, content_type, response.headers) if send_response_headers else (response.content, content_type)
        
        elif status_code == 500 and forum_dir == "distcourts":
            return (response.content, content_type, response.headers) if send_response_headers else (response.content, content_type)
        
        # Raise an exception for other unhandled bad status codes (4xx/5xx, including 429 if not handled above)
        response.raise_for_status() 

        # --- Content Extraction ---
        if json_response:
            try:
                content_to_return = response.json()
            except (ValueError, TypeError) as e:
                err['Error'] = f"JSON decode failed: {e}"
                log.error(f"JSON decode error for {url}: {e}")
                return (content_to_return, '', response.headers) if send_response_headers else (content_to_return, '')
        else:
            content_to_return = response.content
            
    except requests.RequestException as e:
        err['Error'] = e
        log.error(f"{url} error: {e}")
        # Return empty content and empty/None headers on request failure
        return (content_to_return, '', None) if send_response_headers else (content_to_return, '')
    
    # --- Final Successful Return ---
    if send_response_headers:
        return content_to_return, content_type, response.headers
    else:
        return content_to_return, content_type

def session_get_response_with_post_method(
    forum_dir, session, url, log, headers, tout,
    data=None, json_response=None, params=None,
    stream=None, https=True, json_data=None, err={}
):
    content_type = ''
    data_to_update = {}
    if data:
        data_to_update['data'] = data
    if stream:
        data_to_update['stream'] = True
    if json_data:
        data_to_update['json'] = json_data
    data_to_update['verify'] = False
    content_to_return = {} if json_response else ''
    try:
        start_time = datetime.now(pytz.timezone('Asia/Kolkata'))
        log.info(f"{url} hit started at {start_time}")
        response = session.post(url, headers=headers, **data_to_update, timeout=tout)
        status_code = response.status_code
        content_type = response.headers['Content-Type'] if "Content-Type" in response.headers else ''
        if not content_type:
            content_type = response.headers['content-type'] if "content-type" in response.headers else ''
        if status_code == 403:
            log.warn(f"{url} hit blocked")
        elif status_code == 500 and forum_dir == "distcourts":
            return response.content, content_type
        response.raise_for_status()
        if json_response:
            try:
                content_to_return = response.json()
            except (ValueError, TypeError) as e:
                err['Error']=e
                return content_to_return, ''
        else:
            content_to_return = response.content
    except requests.RequestException as e: 
        return content_to_return, ''

    return content_to_return, content_type


def request_get_response(
    forum_dir, url, log, headers, tout,
    data=None, json_response=None, params=None,
    stream=None, https = True
):
    data_to_update = {}
    content_type = ''
    content_to_return = {} if json_response else ''
    if data:
        data_to_update['data'] = data
    elif params:
        data_to_update['params'] = params
    if stream:
        data_to_update['stream'] = True
    data_to_update['verify'] = False

    try:
        start_time = datetime.now(pytz.timezone('Asia/Kolkata'))
        log.info(f"started at {start_time}")
        response = requests.get(url, headers=headers, **data_to_update, timeout=tout)
        log.url_hit(url=url, start_time=start_time)
        status_code = response.status_code
        content_type = response.headers['Content-Type'] if "Content-Type" in response.headers else ''
        if not content_type:
            content_type = response.headers['content-type'] if "content-type" in response.headers else ''
        if status_code == 403:
            log.request_blocked(url=url, forum_dir=forum_dir)
        elif status_code == 500 and forum_dir == "distcourts":
            return response.content, content_type
        response.raise_for_status()
        if json_response:
            try:
                content_to_return = response.json()
            except (ValueError, TypeError) as e:
                log.response_json_decode_error(url=url, forum_dir=forum_dir)
                return content_to_return, ''
        else:
            content_to_return = response.content
    except requests.RequestException as e:
        log.excp(url=url)
        return content_to_return, ''

    return content_to_return, content_type


def request_get_response_with_post_method(
    forum_dir, url, log, headers, tout,
    data, json_response=None, params=None,
    stream=None, https = True
):
    content_type = ''
    content_to_return = {} if json_response else ''
    data_to_update = {}
    if data:
        data_to_update['data'] = data
    if stream:
        data_to_update['stream'] = True
    data_to_update['verify'] = False
    try:
        start_time = datetime.now(pytz.timezone('Asia/Kolkata'))
        log.info(f"started at {start_time}")
        response = requests.post(url, headers=headers, **data_to_update, timeout=tout)
        log.url_hit(url=url, start_time=start_time)
        status_code = response.status_code
        content_type = response.headers['Content-Type'] if "Content-Type" in response.headers else ''
        if not content_type:
            content_type = response.headers['content-type'] if "content-type" in response.headers else ''
        if status_code == 403:
            log.request_blocked(url=url, forum_dir=forum_dir)
        elif status_code == 500 and forum_dir == "distcourts":
            return response.content, content_type
        response.raise_for_status()
        if json_response:
            try:
                content_to_return = response.json()
            except (ValueError, TypeError) as e:
                log.response_json_decode_error(url=url, forum_dir=forum_dir)
                return content_to_return, ''
        else:
            content_to_return = response.content
    except requests.RequestException as e:
        log.excp(url=url)
        return content_to_return, ''

    return content_to_return, content_type


AVAILABLE_METHODS = {
    "GET": {
        "session": session_get_response,
        "request": request_get_response
    },
    "POST": {
        "session": session_get_response_with_post_method,
        "request": request_get_response_with_post_method
    }
}


def make_request(
    forum_dir, url, method, forum, data=None, params=None, session=None,
    request=None, headers=None, timeout=40,
    json_response=None, stream=None
):
    global log
    log = log.bind(forum=forum)

    response_to_return = {
        'content': '',
        'content_type': ''
    }

    method = method.upper()
    if method not in AVAILABLE_METHODS:
        log.unknown_request_method(method.upper())
        return response_to_return

    if not headers:
        headers = {}
    headers['User-Agent'] = USER_AGENT

    fetch_request_method = "session" if not request else "request"

    if not session and fetch_request_method == "session":
        session = get_session_with_retries()


    method_to_use = AVAILABLE_METHODS[method][fetch_request_method]

    content = ''
    content_type = ''
    if fetch_request_method == "session":
        content, content_type = method_to_use(
            forum_dir, session, url, log, headers, timeout,
            data=data, json_response=json_response,
            params=params, stream=stream
        )
    else:
        content, content_type = method_to_use(
            forum_dir, url, log, headers, timeout,
            data=data, json_response=json_response,
            params=params, stream=stream
        )

    response_to_return['content'] = content
    response_to_return['content_type'] = content_type
    return response_to_return


# def get_final_response(s, requests_docs, forum, forum_dir, dynamic_payload_args, retry_limit=1):
#     final_request = None
#     for request_config in requests_docs:
#         if "final_request" in request_config:
#             final_request = request_config
#             continue

#         url = request_config['url']
#         method_name = request_config['method']
#         data = request_config['payload'] if "payload" in request_config else {}
#         params = request_config['params'] if "params" in request_config else {}
#         cur_headers = request_config['headers'] if "headers" in request_config else {}
#         time_out = request_config['timeout'] if "timeout" in request_config else 50
#         stream = request_config['stream'] if "stream" in request_config else False
#         json_response = request_config['json_response'] if "json_response" in request_config else False
#         if "modify_url" in request_config:
#             method_function = import_method_or_module(
#                 request_config['modify_url'][0], request_config['modify_url'][1],
#                 method_name=request_config['modify_url'][2]
#             )
#             if not method_function:
#                 return {}
#             url = url % (method_function())
#         content = make_request(
#             forum_dir, url, method_name, forum, data=data, params=params,
#             session=s, headers=cur_headers, timeout=time_out, stream=stream,
#             json_response=json_response
#         )
#         if not content:
#             return {}

#     if not final_request:
#         return {}

#     final_payload = final_request['payload'] if "payload" in final_request else {}
#     if "dynamic_payload" in final_request and "get_payload_function" in final_request:
#         final_payload_function = import_method_or_module(
#             final_request['get_payload_function'][0], final_request['get_payload_function'][1],
#             method_name=final_request['get_payload_function'][2]
#         )
#         if not final_payload_function:
#             return {}
#         final_payload = final_payload_function(**dynamic_payload_args)

#     if not final_payload:
#         return {}

#     final_request_response = {}
#     retry_count = 0
#     final_req_stream = final_request['stream'] if (
#         "stream" in final_request and final_request['stream']
#     ) else None
#     final_response_json = final_request['json_response'] if (
#         "json_response" in final_request and final_request['json_response']
#     ) else None
#     while True:
#         if retry_count >= retry_limit:
#             break

#         final_request_response = make_request(
#             forum_dir, final_request['url'], final_request["method"], forum,
#             data=final_payload, session=s, headers=final_request['headers'],
#             timeout=final_request['timeout'], json_response=final_response_json,
#             stream=final_req_stream
#         )
#         if final_request_response and (
#             "content" in final_request_response and final_request_response['content']
#         ):
#             break
#         retry_count += 1

#     return final_request_response
