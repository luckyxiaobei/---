with open(r'E:\龙头猎手\gen_monitor.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix the nested quote issue
# Line: L('...{','.join(rising[:3])}...')
# The ',' inside the f-string causes issues
old = "L('                        self._add_alert(\"sector_link\", ms.name, f\"[{tag}] sector link: {ms.name} leads, {'
new = "L('                        followers_str = \",\".join(rising[:3])')\nL('                        self._add_alert(\"sector_link\", ms.name, f\"[{tag}] sector link: {ms.name} leads, {followers_str} follows\", \"info\")')"

if old.strip() in content:
    print("Found old pattern, replacing...")
    content = content.replace(old.strip(), new.strip())
    with open(r'E:\龙头猎手\gen_monitor.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Replaced successfully")
else:
    print("Pattern not found, trying alternate approach...")
    # Find line 319 and fix it
    lines = content.split('\n')
    if len(lines) >= 319:
        cline = lines[318]
        print(f"Line 319: {cline[:100]}")
        # Replace the nested quote conflict
        cline = cline.replace("{',','.join(rising[:3])}", "{\",\".join(rising[:3])}")
        lines[318] = cline
        content = '\n'.join(lines)
        with open(r'E:\龙头猎手\gen_monitor.py', 'w', encoding='utf-8') as f:
            f.write(content)
        print("Fixed line 319")
