# Open Redirect Searcher

![](https://github.com/a-kemeklis/open-redirect-searcher-early-2025/blob/main/explanation_image.png)


### An early-2025 tool to improve web security!
----

### How to use it:

The script will crawl your website and analyze the various URLs it finds. It will flag URLs which may be open redirects for manual analysis. This Python script can be downloaded and run to test your website with:

    python3 open_redirect_searcher.py https://www.your_website.com/
    
An ./outputs directory will be created (in the directory you run the script from), and it will contain a **log_...** file for your site!

### How it works:

This script starts by loading a single the base URL provided (for example, https://www.your_website.com), analyzing the URL for any open redirect, extracting any new URLs found and adding them to a crawl queue, selecting a new URL to check from the crawl queue, and repeating the process. The script maintains a save state which can be loaded. URLs are selected randomly with a bias added towards more unique URLs (a custom uniqueness scoring algorithm is implemented)!

```mermaid
flowchart TD
    st([Add base URL to queue and select as current URL]) --> op1[Load current URL]
    op1 --> cond1{Is current a potential open redirect?}
    cond1 -- no --> op3
    cond1 -- yes --> op2[Add the current URL as a potential finding to the ./output/log_... file]
    op2 --> op3[Extract new URLs and add to queue]
    op3 --> cond2{Any URLs left in the queue?}
    cond2 -- yes --> op4[Select new current URL randomly and unique-biased from queue]
    op4 --> op1
    cond2 -- no --> e([Exit])
```

### More details:
This tool was written in early 2025 (before LLMs got so good)! Now, AI has made tools like this largely obsolete. I am releasing this tool as a historical reference and as a very quick way for anyone to evaluate their website.

**Attention website owners:** Please do not consider this tool to perform an extensive review of your website... much stronger AI-augmented tools can perform much more thorough crawling of your website.

If you are interested in more thorough security analysis of your website, please get in touch with me here https://www.linkedin.com/in/andrew-kemeklis-b27b11247/ on LinkedIn! I am happy to help websites that are just getting started, nonprofit, etc. without any need for payment!

Let's make the web safer!
