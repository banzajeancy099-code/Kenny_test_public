#!/usr/bin/env python3
"""One-request Bzzoiro quota preflight. Never prints or persists token material."""
import os, re, sys, json
from datetime import datetime, timezone
import requests

URL="https://sports.bzzoiro.com/api/v2/leagues/?limit=1"
MIN_REMAINING=2500

def parse_param(header, key):
    if not header: return None
    m=re.search(r'(?:^|[;,])\\s*'+re.escape(key)+r'=(\\d+)',header)
    return int(m.group(1)) if m else None

def main():
    candidates=[("BZZOIRO_API_KEY_5",os.getenv("BZZOIRO_API_KEY_5","").strip()),
                ("BZZOIRO_API_KEY",os.getenv("BZZOIRO_API_KEY","").strip())]
    chosen=None
    for name,token in candidates:
        if not token: continue
        try:
            r=requests.get(URL,headers={"Authorization":f"Token {token}","Accept":"application/json"},timeout=25)
        except requests.RequestException as exc:
            print(json.dumps({"status":"NETWORK_ERROR","error_type":type(exc).__name__}))
            return 2
        if r.status_code==401:
            continue
        if r.status_code==429:
            try: body=r.json()
            except ValueError: body={}
            print(json.dumps({"status":"QUOTA_OR_RATE_LIMITED","http_status":429,
              "api_error_code":body.get("code"),"retry_after":r.headers.get("Retry-After"),
              "token_name":name,"token_exposed":False}))
            return 3
        if r.status_code!=200:
            print(json.dumps({"status":"PREFLIGHT_HTTP_ERROR","http_status":r.status_code,
                              "token_name":name,"token_exposed":False}))
            return 4
        remaining=parse_param(r.headers.get("RateLimit"),"r")
        quota=parse_param(r.headers.get("RateLimit-Policy"),"q")
        reset=parse_param(r.headers.get("RateLimit"),"t")
        # Bzzoiro documents absence of RateLimit headers as an unlimited account.
        if remaining is not None and remaining<MIN_REMAINING:
            print(json.dumps({"status":"INSUFFICIENT_DAILY_QUOTA","remaining":remaining,
              "required_minimum":MIN_REMAINING,"quota":quota,"reset_seconds":reset,
              "token_name":name,"api_calls_made":1,"token_exposed":False}))
            return 5
        chosen={"status":"PREFLIGHT_PASSED","remaining":remaining,"quota":quota,
                "reset_seconds":reset,"token_name":name,"api_calls_made":1,
                "checked_at_utc":datetime.now(timezone.utc).isoformat(),
                "unlimited_header_absent":remaining is None,"token_exposed":False}
        output=os.getenv("GITHUB_OUTPUT")
        if output:
            with open(output,"a",encoding="utf-8") as f:
                f.write(f"token_name={name}\\n")
                f.write("preflight_passed=true\\n")
        print(json.dumps(chosen,indent=2))
        return 0
    print(json.dumps({"status":"NO_VALID_CONFIGURED_TOKEN","api_calls_made":0,"token_exposed":False}))
    return 6

if __name__=="__main__": sys.exit(main())
