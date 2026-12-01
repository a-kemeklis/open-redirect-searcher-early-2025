import requests
import sys
import re
import os
import pickle
import time
import random

from urllib.parse import urljoin, urlparse, parse_qs
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

DEBUG_LOG = False
def debug_print(text_contents):
 if DEBUG_LOG:
  message = ""
  for text_content in text_contents:
   message = message + str(text_content) + " "
  print (message)

# Other possible user agents:
#  Mozilla/5.0 (X11; Linux i686; rv:60.0) Gecko/20100101 Firefox/60.0
#  Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/60.0.3112.113 Safari/537.36
#  Mozilla/5.0 (Windows NT 10.0; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/56.0.2924.87 Safari/537.36 OPR/43.0.2442.991
HEADERS = {
 "User-Agent": "Mozilla/5.0 (Linux; Android 15) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.7049.38 Mobile Safari/537.36",
 "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
 "Accept-Language": "en-US,en;q=0.5",
 "Accept-Encoding": "gzip,deflate",
 "Connection": "close",
 "DNT": "1",
 "Upgrade-Insecure-Requests": "1",
}

def get_url_params(url):
 parsed_url = urlparse(url)
 params = parse_qs(parsed_url.query)
 return params

def is_image_pdf_or_xml_url(url):
 return urlparse(url).path.lower().endswith((".pdf", ".png", ".jpg", ".jpeg", ".xls", ".xml", ".docx", ".doc", ".mp4", ".webm", ".webp", ".mp3"))

def is_js_url(url):
 return urlparse(url).path.lower().endswith(".js")

def do_request(url, delay):
 time.sleep(delay)
 try:
  response = requests.get(url, headers=HEADERS, timeout=10, verify=False, allow_redirects=True)
  return response
 except ProtocolError:
  print ("Request protocol error (possibly due to WAF), waiting 10 minutes before retry. URL", url, file=sys.stderr)
  time.sleep(600)
  return
 except Exception as e:
  print ("Unable to connect. URL", url, file=sys.stderr)
  time.sleep(5)
  return requests.Response()

already_seen_url_string_domain_parts = {}
already_seen_url_string_dirs_parts = {}
already_seen_url_string_params_parts = {}

def calculate_url_uniqueness_score(url, url_params):
 url_string = url.replace("https://", "").replace("http://", "")
 url_string_domain = url_string.split("/")[0]
 url_string_domain_parts = url_string_domain.split(".")
 url_string_dirs_parts = url_string.split("/")[1:]

 uniqueness = 0

 domain_part_index = 0
 for url_string_domain_part in url_string_domain_parts:
  part_tuple = (url_string_domain_part, domain_part_index)
  if not part_tuple in already_seen_url_string_domain_parts:
   already_seen_url_string_domain_parts[part_tuple] = 0
   debug_print (["New domain part:", part_tuple])
   uniqueness = uniqueness + 1
  else:
   already_seen_url_string_domain_parts[part_tuple] = already_seen_url_string_domain_parts[part_tuple] + 1
  domain_part_index = domain_part_index + 1

 dir_part_index = 0
 for url_string_dirs_part in url_string_dirs_parts:
  url_string_dirs_part = url_string_dirs_part.split("?")[0]
  part_tuple = (url_string_dirs_part, dir_part_index)
  if not part_tuple in already_seen_url_string_dirs_parts:
   debug_print (["New dir part:", part_tuple])
   already_seen_url_string_dirs_parts[part_tuple] = 0
   uniqueness = uniqueness + 1
  else:
   already_seen_url_string_dirs_parts[part_tuple] = already_seen_url_string_dirs_parts[part_tuple] + 1
  dir_part_index = dir_part_index + 1

 params_part_index = 0
 for param_name, param_values in url_params.items():
  #debug_print (["Analyze uniqueness in param:", param_name])
  part_tuple = (param_name, params_part_index)
  if not part_tuple in already_seen_url_string_params_parts:
   debug_print (["New param:", part_tuple])
   already_seen_url_string_params_parts[part_tuple] = 0
   uniqueness = uniqueness + 1
  else:
   already_seen_url_string_params_parts[part_tuple] = already_seen_url_string_params_parts[part_tuple] + 1
  params_part_index = params_part_index + 1

 return uniqueness

BASE_URL = None
if len(sys.argv) > 1:
 BASE_URL = sys.argv[1]
 print ("Got base URL:", BASE_URL)
else:
 print ("No base URL found from command-line parameters")
 sys.exit(1)

already_analyzed_url_bases = []
already_analyzed_javascript = {}
already_seen = []
to_crawl = [BASE_URL]
to_crawl_linked_from = [[]]
to_crawl_weights = [1]
unable_to_connect_in_a_row_counter = 0
save_state_counter = 0

searcher_output_directory = "output/"
if not os.path.exists(searcher_output_directory):
 try:
  os.makedirs(searcher_output_directory)
 except OSError as e:
  print ("Could not create output directory:", e)
  sys.exit(1)

base_url_for_file_name_inclusion = re.sub(r'[^a-zA-Z]', "_", BASE_URL)
log_filename = searcher_output_directory + "log_" + base_url_for_file_name_inclusion
log_file = None
try:
 log_file = open(log_filename, "a")
except Exception as e:
 print ("Could not open log file:", e)
 sys.exit(1)

save_filename = searcher_output_directory + "save_" + base_url_for_file_name_inclusion
if os.path.exists(save_filename):
 with open(save_filename, 'rb') as save_file:
  save_obj = pickle.load(save_file)
  already_analyzed_url_bases = save_obj['already_analyzed_url_bases']
  already_analyzed_javascript = save_obj['already_analyzed_javascript']
  already_seen = save_obj['already_seen']
  to_crawl = save_obj['to_crawl']
  to_crawl_linked_from = save_obj['to_crawl_linked_from']
  to_crawl_weights = save_obj['to_crawl_weights']
  already_seen_url_string_domain_parts = save_obj['already_seen_url_string_domain_parts']
  already_seen_url_string_dirs_parts = save_obj['already_seen_url_string_dirs_parts']
  already_seen_url_string_params_parts = save_obj['already_seen_url_string_params_parts']

def save_state():
 with open(save_filename, 'wb') as save_file:
  save_obj = {}
  save_obj['already_analyzed_url_bases'] = already_analyzed_url_bases
  save_obj['already_analyzed_javascript'] = already_analyzed_javascript
  save_obj['already_seen'] = already_seen
  save_obj['to_crawl'] = to_crawl
  save_obj['to_crawl_linked_from'] = to_crawl_linked_from
  save_obj['to_crawl_weights'] = to_crawl_weights
  save_obj['already_seen_url_string_domain_parts'] = already_seen_url_string_domain_parts
  save_obj['already_seen_url_string_dirs_parts'] = already_seen_url_string_dirs_parts
  save_obj['already_seen_url_string_params_parts'] = already_seen_url_string_params_parts
  pickle.dump(save_obj, save_file)

def finding_print(text_contents):
 message = "FINDING: "
 for text_content in text_contents:
  message = message + str(text_content) + " "
 print (message, file=log_file, flush=True)

while len(to_crawl) > 0:
 save_state_counter = save_state_counter + 1
 if save_state_counter == 100:
  save_state()
  save_state_counter = 0

 debug_print (["____________________________________________________________________________________________________\n"])
 curr_crawl_url = random.choices(to_crawl, weights=to_crawl_weights, k=1)[0]
 debug_print (["Crawling:", curr_crawl_url])
 debug_print (["Crawl queue:", to_crawl])
 curr_crawl_url_index = to_crawl.index(curr_crawl_url)
 curr_crawl_url_is_js = is_js_url(curr_crawl_url)

 try:
  response = do_request(curr_crawl_url, 3 + unable_to_connect_in_a_row_counter * 2)
 except KeyboardInterrupt:
  save_state()
  log_file.close()
  sys.exit(0)
 except:
  print ("No response. URL", curr_crawl_url, file=sys.stderr)
  unable_to_connect_in_a_row_counter = unable_to_connect_in_a_row_counter + 1
  continue
 debug_print (["Got response. URL", curr_crawl_url])

 unable_to_connect_in_a_row_counter = 0
 del to_crawl[curr_crawl_url_index]
 del to_crawl_weights[curr_crawl_url_index]
 curr_crawl_url_linked_froms = to_crawl_linked_from[curr_crawl_url_index]
 del to_crawl_linked_from[curr_crawl_url_index]

 curr_crawl_url_params = get_url_params(curr_crawl_url)
 debug_print (["Got params:", curr_crawl_url_params])

 response_text = response.text

 if response.history: # detect redirects and log
  debug_print (["Got history:", response.history])
  redirect_urls = []
  for response_history_entry in response.history:
   response_history_url = response_history_entry.url
   if curr_crawl_url != response_history_url:
    redirect_urls.append(response_history_url)
  redirect_urls.append(response.url)

  for redirect_url in redirect_urls:
   debug_print (["Got history URL:", redirect_url])
   history_url_contains_param_value = False
   for curr_crawl_url_param_name, curr_crawl_url_param_values in curr_crawl_url_params.items():
    for curr_crawl_url_param_value in curr_crawl_url_param_values:
     if curr_crawl_url_param_value in redirect_url:
      history_url_contains_param_value = True 
 
   if history_url_contains_param_value:
    finding_print (["Redirect with param value in final URL from", curr_crawl_url, "to", redirect_url])
   else:
    finding_print (["Redirect with no param from", curr_crawl_url, "to", redirect_url])
 else:
  debug_print (["No history"])

 debug_print (["Got response text", response_text])

 urls_found = []

 url_matches = re.findall(r'[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b([-a-zA-Z0-9()@:%_\+.~#?&//=]*)', response_text) # extract generic urls
 debug_print (["Got ", len(urls_found), "URLs from response text"])
 for url_match in url_matches:
  url_match = url_match.split("#")[0]
  debug_print (["Analyze URL", url_match])
  if BASE_URL in url_match and url_match.split(BASE_URL)[0].count("/") <= 2:
   debug_print ([" Confirmed internal URL to target", url_match])
   if not is_image_pdf_or_xml_url(url_match):
    debug_print ([" Confirmed non PDF/XML"])
    if url_match not in urls_found:
     urls_found.append(url_match)

 link_matches = re.findall(r'<[aA].*href=["\']{0,1}(.*?)["\']', response_text) # extract links
 debug_print (["Got", len(link_matches), "links from response text"])
 for link_match in link_matches:
  link_match = link_match.split("#")[0]
  debug_print (["Analyze link", link_match])
  if not is_image_pdf_or_xml_url(link_match):
   debug_print ([" Confirmed non PDF/XML"])
   try:
    new_url = urljoin(curr_crawl_url, link_match)
    debug_print ([" Built full URL", new_url])
    if BASE_URL in new_url and new_url.split(BASE_URL)[0].count("/") <= 2:
     debug_print ([" Confirmed internal URL to target", new_url])
     if new_url not in urls_found:
      urls_found.append(new_url)
   except:
    pass

 for url_found in urls_found:
  if is_js_url(url_found):
   if url_found in already_analyzed_javascript: # avoid reanalysis
    js_findings = already_analyzed_javascript[url_found]
    if len(js_findings) > 0:
     for curr_crawl_url_linked_from in curr_crawl_url_linked_froms:
      finding_print (["Non JS URL",  curr_crawl_url_linked_from, "links to potentially vulnerable JS in URL", url_found, "with", len(js_findings), "findings"])

 for url_found in urls_found:
  debug_print ([" Review URL found", url_found])
  if url_found in to_crawl:
   to_crawl_index = to_crawl.index(url_found)
   if is_js_url(url_found):
    to_crawl_linked_from[to_crawl_index].extend(curr_crawl_url_linked_froms)
   else:
    to_crawl_linked_from[to_crawl_index].append(curr_crawl_url)
  if url_found not in already_seen:
   already_seen.append(url_found)
   to_crawl.append(url_found)
   to_crawl_url_params = get_url_params(url_found)
   uniqueness_score = calculate_url_uniqueness_score(url_found, to_crawl_url_params)
   debug_print ([" Adding URL to crawl queue", url_found, "with uniqueness score", uniqueness_score])
   to_crawl_weights.append(uniqueness_score) # weight crawl URLs based on uniqueness
   to_crawl_linked_from_list = []
   if is_js_url(url_found):
    to_crawl_linked_from_list.extend(curr_crawl_url_linked_froms)
   else:
    to_crawl_linked_from_list.append(curr_crawl_url)
   to_crawl_linked_from.append(to_crawl_linked_from_list)

save_state()
