with open('app/config.py', 'r') as f:
    content = f.read()
    # Find the OPENAI_API_KEY line
    for line in content.split('\n'):
        if 'OPENAI_API_KEY' in line:
            print(line)