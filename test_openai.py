"""Test OpenAI API key directly."""
from openai import OpenAI
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv('OPENAI_API_KEY')
print(f'Key: {api_key[:20]}...')
client = OpenAI(api_key=api_key)
response = client.chat.completions.create(
    model='gpt-4o-mini',
    messages=[{'role': 'user', 'content': 'Hello'}],
    max_tokens=10
)
print('OpenAI direct works!')
print(response.choices[0].message.content)