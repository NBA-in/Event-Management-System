import os, re
d = r"c:\Users\noyal\Downloads\New folder\event_management_system\templates"
for f in os.listdir(d):
    if f.endswith('.html'):
        p = os.path.join(d, f)
        with open(p, 'r', encoding='utf-8') as file: 
            content = file.read()
        content = re.sub(r'{%\s*end\s+(\w+)\s*%}', r'{% end\1 %}', content)
        with open(p, 'w', encoding='utf-8') as file: 
            file.write(content)
print("Fixed end tags in templates.")
