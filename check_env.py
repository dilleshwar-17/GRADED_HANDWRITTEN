import os
print('OPENAI_API_KEY env:', repr(os.environ.get('OPENAI_API_KEY', 'NOT SET'))[:60])
print('AI_GATEWAY_API_KEY env:', repr(os.environ.get('AI_GATEWAY_API_KEY', 'NOT SET'))[:60])