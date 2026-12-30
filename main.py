import os
import json
from certifi import contents
from dotenv import load_dotenv
import openai
from urllib3 import response
from scraper import fetch_website_contents, fetch_website_links
from openai import OpenAI
import requests


load_dotenv(override=True)
api_key=os.getenv('GROQ_API_KEY')
MODEL = 'openai/gpt-oss-20b'
edDonner = "https://edwarddonner.com"
hugging_face = "http://huggingface.co"

def sendLLMRequest(messages):
    return requests.post(
    "https://api.groq.com/openai/v1/chat/completions",
    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    json={
    "model": "openai/gpt-oss-20b",
    "reasoning_effort": "low",
    "messages": messages
    })



openai = OpenAI(
    api_key=api_key,
    base_url="https://api.groq.com/openai/v1",
)

links = fetch_website_links("https://edwarddonner.com")

link_system_prompt = """
you are provided with a list of links found on a webpage.
you are able to decide which of the links would be most relevant to include in a brochure about a company,
such as the links to an about page, or a Company page, or Careers/Jobs pages.
You should respond in JSON as in this example :
{
    "links": [
    {"type": "about page", "url" : "https://full.url/goes/here/about"},
    {"type": "careers page", "url" : "https://another.full.url/careers"},
    ]
}

"""

def get_links_user_prompt(url):
    user_prompt = f"""
    Here is the list of links on the website {url} -
    Please decide which of these are relevant web links for a brochure about the company,
    respond with the full http URL in JSON format.
    Do not include Terms of Service, Privacy, email links.

    Links (some might be relative links):
    """
    links = fetch_website_links(url)
    user_prompt += "\n".join(links)
    return user_prompt




def select_relevant_links(url):
    response = openai.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content" : link_system_prompt
            },
            {
                "role": "user",
                "content" : get_links_user_prompt(url)
            }
        ],
        response_format={"type": "json_object"}
    )
    result = response.choices[0].message.content
    links = json.loads(result)
    return links

def fetch_page_and_all_relevant_links(url):
    print(url)
    contents = fetch_website_contents(url)
    links = select_relevant_links(url)
    result = f"## Landing Page: \n\n{contents}\n## Relevant Links: \n"

    for link in links['links']:
        result += f"\n\n### Link {link['type']}\n"
        result += fetch_website_contents(link["url"])
    return result

# print(fetch_page_and_all_relevant_links(hugging_face))

brochure_system_prompt = """
You are an assistant that analyzes the contents of several relevant pages from a company website
and creates a short brochure about the company for prospective customers, investors and recruits.
Respond in markdown without code blocks.
Include details of company culture, customers and careers/jobs if you have the information. 
"""

def get_brochure_user_prompt(company_name, url):
    user_prompt = f"""
    You are looking at a company called: {company_name}
    Here are the contents of its landing page and other relevant pages;
    use this information to build a short brochure of the company in markdown without code blocks. \n\n
    """
    user_prompt += fetch_page_and_all_relevant_links(url)
    user_prompt += user_prompt[0:5_000]
    return user_prompt


# print (get_brochure_user_prompt("Ed Donner", edDonner))

def create_brochure(company_name,url):
    response = openai.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": brochure_system_prompt},
            {"role": "user", "content": get_brochure_user_prompt(company_name,url)},
        ]
    )
    result = response.choices[0].message.content
    return result

print(create_brochure("Ed Donner", edDonner))

