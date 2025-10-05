import requests
import json # Used to pretty-print the JSON response

url = 'https://www.naukri.com/jobapi/v3/search?noOfResults=20&urlType=search_by_keyword&searchType=adv&keyword=python%2C%20java&pageNo=1&experience=0&k=python%2C%20java&experience=0&experience=0&qproductJobSource=2&naukriCampus=true&nignbevent_src=jobsearchDeskGNB&seoKey=python-java-jobs&src=directSearch&latLong='

headers = {
    'accept': 'application/json',
    'accept-language': 'en-US,en;q=0.6',
    'appid': '109',
    # **CRITICAL: The Authorization Bearer token is session-specific and will expire.**
    'authorization': 'Bearer eyJraWQiOiIzIiwidHlwIjoiSldUIiwiYWxnIjoiUlM1MTIifQ.eyJ1ZF9yZXNJZCI6Mjg1NzIxOTMyLCJzdWIiOiIyOTY3ODI4OTIiLCJ1ZF91c2VybmFtZSI6ImFtaXNoc2luZ2gxMjEwQGdtYWlsLmNvbSIsInVkX2lzRW1haWwiOnRydWUsImlzcyI6IkluZm9FZGdlIEluZGlhIFB2dC4gTHRkLiIsInVzZXJBZ2VudCI6Ik1vemlsbGEvNS4wIChXaW5kb3dzIE5UIDEwLjA7IFdpbjY0OyB4NjQpIEFwcGxlV2ViS2l0LzUzNy4zNiAoS0hUTUwsIGxpa2UgR2Vja28pIENocm9tZS8xMzEuMC4wLjAgU2FmYXJpLzUzNy4zNiIsImlwQWRyZXNzIjoiMjQwNToyMDE6YTAwMDphMDY4OmY4Yjg6OTg2ZDplMWM6N2IwNyIsInVkX2lzVGVjaE9wc0xvZ2luIjpmYWxzZSwidXNlcklkIjoyOTY3ODI4OTIsInN1YlVzZXJUeXBlIjoiIiwidXNlclN0YXRlIjoiQVVUSEVOVElDQVRFRCIsInVkX2lzUGFpZENsaWVudCI6ZmFsc2UsInVkX2VtYWlsVmVyaWZpZWQiOnRydWUsInVzZXJUeXBlIjoiam9ic2Vla2VyIiwic2Vzc2lvblN0YXRUaW1lIjoiMjAyNC0xMi0wM1QxNTo1NjoxOSIsInVkX2VtYWlsIjoiYW1pc2hzaW5naDEyMTBAZ21haWwuY29tIiwidXNlclJvbGUiOiJ1c2VyIiwiZXhwIjoxNzU5NDEwMTQzLCJ0b2tlblR5cGUiOiJhY2Nlc3NUb2tlbiIsImlhdCI6MTc1OTQwNjU0MywianRpIjoiYjNlNzI4MTNmYjgyNDZjYWIzODNhODA1OGVkMmRkNGIiLCJwb2RJZCI6InByb2QtNTRiOGM2ZDk4LWt3bHFnIn0.MlNv4xdm12tvKbLU6O694lsiz25d7dZzTsNWJpp2_6iR4LPdi06-NlQo-LW9KMt74Ss-6gLY7pIagLsgkhiyS5VaUNjMF7OQKFTcCc12rA7TAJPBwWQUTxxuyrj-LMY_zjX-IXH1xkfuaRsXEHLMjzrfsPFaTf_nlTaZQkFzbuHr662yTxO3oz3ciIifMp-7LWma1RbnSuJeuIiDnvmhkE29m5Q3_wf81YacO0G23F2Qbzxy0dFpQzrNd3moil4IUTYRiH5PxswacyuHAOP0Pxl3NB2kM3tnJLB1CNKeszLssxXZtjPSLF7hdl1A1MOA7207q3kkaB2JWWIhKobP7A',
    'clientid': 'd3skt0p',
    'content-type': 'application/json',
    'gid': 'LOCATION,INDUSTRY,EDUCATION,FAREA_ROLE',
    'nkparam': 'D+lnmAVmn4KlTSASTqA1GJxCGCdpL68bZsGmtVyC4AErRbSWCkkbsgu3aUR728YnLxBg1rMvTsh+ohNAMBtscQ==',
    'priority': 'u=1, i',
    'referer': 'https://www.naukri.com/python-java-jobs?k=python%2C%20java&experience=0&qproductJobSource=2&naukriCampus=true&experience=0&nignbevent_src=jobsearchDeskGNB',
    'sec-ch-ua': '"Chromium";v="140", "Not=A?Brand";v="24", "Brave";v="140"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-origin',
    'sec-gpc': '1',
    'systemid': 'Naukri',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
}

# The '-b' option in curl is for cookies. We compile them into a single string for the 'Cookie' header.
cookie_string = (
    'J=0; PS=824306b2c3d255aa28a4b289ac57516d8e4fe0e5da6b793926e2eff60589b0f7ff003c62a2e1a36431b890266d0ecd01; '
    'nauk_rt=b3e72813fb8246cab383a8058ed2dd4b; nauk_sid=b3e72813fb8246cab383a8058ed2dd4b; '
    'nauk_otl=b3e72813fb8246cab383a8058ed2dd4b; nauk_ps=campus; '
    'nauk_at=eyJraWQiOiIzIiwidHlwIjoiSldUIiwiYWxnIjoiUlM1MTIifQ.eyJ1ZF9yZXNJZCI6Mjg1NzIxOTMyLCJzdWIiOiIyOTY3ODI4OTIiLCJ1ZF91c2VybmFtZSI6ImFtaXNoc2luZ2gxMjEwQGdtYWlsLmNvbSIsInVkX2lzRW1haWwiOnRydWUsImlzcyI6IkluZm9FZGdlIEluZGlhIFB2dC4gTHRkLiIsInVzZXJBZ2VudCI6Ik1vemlsbGEvNS4wIChXaW5kb3dzIE5UIDEwLjA7IFdpbjY0OyB4NjQpIEFwcGxlV2ViS2l0LzUzNy4zNiAoS0hUTUwsIGxpa2UgR2Vja28pIENocm9tZS8xMzEuMC4wLjAgU2FmYXJpLzUzNy4zNiIsImlwQWRyZXNzIjoiMjQwNToyMDE6YTAwMDphMDY4OmY4Yjg6OTg2ZDplMWM6N2IwNyIsInVkX2lzVGVjaE9wc0xvZ2luIjpmYWxzZSwidXNlcklkIjoyOTY3ODI4OTIsInN1YlVzZXJUeXBlIjoiIiwidXNlclN0YXRlIjoiQVVUSEVOVElDQVRFRCIsInVkX2lzUGFpZENsaWVudCI6ZmFsc2UsInVkX2VtYWlsVmVyaWZpZWQiOnRydWUsInVzZXJUeXBlIjoiam9ic2Vla2VyIiwic2Vzc2lvblN0YXRUaW1lIjoiMjAyNC0xMi0wM1QxNTo1NjoxOSIsInVkX2VtYWlsIjoiYW1pc2hzaW5naDEyMTBAZ21haWwuY29tIiwidXNlclJvbGUiOiJ1c2VyIiwiZXhwIjoxNzU5NDEwMTQzLCJ0b2tlblR5cGUiOiJhY2Nlc3NUb2tlbiIsImlhdCI6MTc1OTQwNjU0MywianRpIjoiYjNlNzI4MTNmYjgyNDZjYWIzODNhODA1OGVkMmRkNGIiLCJwb2RJZCI6InByb2QtNTRiOGM2ZDk4LWt3bHFnIn0.MlNv4xdm12tvKbLU6O694lsiz25d7dZzTsNWJpp2_6iR4LPdi06-NlQo-LW9KMt74Ss-6gLY7pIagLsgkhiyS5VaUNjMF7OQKFTcCc12rA7TAJPBwWQUTxxuyrj-LMY_zjX-IXH1xkfuaRsXEHLMjzrfsPFaTf_nlTaZQkFzbuHr662yTxO3oz3ciIifMp-7LWma1RbnSuJeuIiDnvmhkE29m5Q3_wf81YacO0G023F2Qbzxy0dFpQzrNd3moil4IUTYRiH5PxswacyuHAOP0Pxl3NB2kM3tnJLB1CNKeszLssxXZtjPSLF7hdl1A1MOA7207q3kkaB2JWWIhKobP7A; '
    'is_login=1; failLoginCount=0; test=naukri.com; _t_ds=57203401759406543-75720340-05720340; '
    'bm_mi=9FEFDB25A1353388B406C08FBE7ADFAB~YAAQHFM2FzFUiJ+ZAQAAI1XNpB27uIsn/DQT5HUBrxUWYlNmsHR/YcXRzIIXigsmFrdVKOH5ftc3ky9Yc5kYmqAV5zueurRmkN2EpHbeQaqxvrT/xeg2KW+m6vUicfpoDQaZW3vLwmVUI7YKfbkTwk0Nd7ugwCYNki+Js/FWuU6BxrGyi52wnDDvux8DZ+6ka2sb1MUo2qTr+VmbkVKVMxziBW5SpEdI7zEkgKTYzjYqRX4v/s/eQtu5K8iqTBtyGa/Upoyw4dKlcnbCekGpTmAppAZjmlO0qRk/Ob4XlJO0hTtNsvp1oQYvsksTRkk7PxqL+/C4jePAOERSwYTY4=~1; '
    'ak_bmsc=7150FB641451DEE9C01E2EDDBB2328F9~000000000000000000000000000000~YAAQHFM2F1RUiJ+ZAQAAQlnNpB0S8JIoAKBUerQR2uX1WZfbesQPNH7F62xAABA+Cy6HhG6Ehop73N/QjXBZel6lK0shZHpEtLm9lkQ+i/cfDOnY6y8bb4C4blwK5o96kavyLvXHDLiBA2ySobV8chhRND4v4EdlCjyF5Mfy4s5Oneqo0N58E/BbVUNh2lNHevqJjhKIdAXT7Owuzq3Zk3IPz1v82QT7h0EBvapFAIwusIXXSSkCyMsmkZ+FlKfr5jFJRKE/4fVaFBtDyYkXk+usk9Mv5oKigDKoK8mYNm7KrXfBCgGKbTOJ+jegSBaJTYNCtytG9LB3OTN56sIAKL6QnzozzQYkcvkvscVvGrRwjRgsIeZPAfGH5yK3w7vcOPpeyZ/kM1w3SxbA1E4Xj46OeL5Qjc56wWIxNopM4sMBS7PALLt8vfk5Itg5jLu3fu2ghKUZaNRZE1CAkkDNURojDN60coUciUeLN0mxftZjJzQN+qYGDfVXCPeEHI4e+N0uAQTnpngef2LubWeUah0VnVWV1ZzojA==; '
    'HOWTORT=ul=1759406566349&r=https%3A%2F%2Fwww.naukri.com%2Fmnjuser%2Fhomepage&hd=1759406566699; '
    'bm_sv=EFDE0ECB534630F7FCF82BCE55CAD83F~YAAQHFM2F0BgiJ+ZAQAAVofOpB1aT5npmox/DrKGuy5AAi6Vfox4OwRxPk0y6qaLr1CqHqtuqJGUuZ6CRSKjST+0UuZjLot69YaNqtgWCL0tvTMC4lbi0ziDkYXkJ67f0Qj6yYksDboraZ0gqPrTppiVAcUbvVRo8GYhvdS9Hdvnk5JKEgatPPSudw1fYGRIVbsqgrSFyTZ4eaFyvsxjoqrWf87EcOWsX6KywdMYFMRS+AekbpbrYdGnAF5vIUhgnQ==~1'
)
headers['Cookie'] = cookie_string


try:
    # Make the GET request
    response = requests.get(url, headers=headers)
    
    # The API returns JSON data
    if response.status_code == 200:
        data = response.json()
        print("Request successful! Retrieved Job Search API Data (first 5 jobs):")
        
        # Print a formatted snippet of the job results
        if 'jobDetails' in data and data['jobDetails']:
            print(json.dumps(data['jobDetails'][:5], indent=4))
        else:
            print("No job details found in the response.")
            
    else:
        print(f"Request failed with status code: {response.status_code}")
        # Print the reason for failure if available
        print(response.text)

except requests.exceptions.RequestException as e:
    print(f"An error occurred: {e}")