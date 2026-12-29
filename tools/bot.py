"""What the repository does by itself. Only the standard library, so that nothing has to be fetched for it.

  bot.py ask <event.json> <out>   looks at a request: whose it is, the newest release, the checks of buoy-dev
  bot.py renew <out>              looks for later versions of all that is taken already
  bot.py take <out> [<n>]         puts the first, or that one, of what came of `ask` or `renew` in its place

`ask` and `renew` handle what strangers have made and need no right to write. `take` writes, so it opens nothing of theirs, and what the
others say of it only ever makes it more careful: whether something may go in by itself it finds out anew.
What strangers wrote is data: it goes into files and code blocks, never into a command.
"""
import hashlib, json, os, pathlib, re, shutil, subprocess, sys, urllib.error, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = os.environ.get('BUOY_API', 'https://api.github.com')
SITE = os.environ.get('BUOY_SITE', 'https://github.com')
CHECK = os.environ.get('BUOY_DEV', str(ROOT / 'buoy-dev.exe'))
FILE, PROOF, KEEP, MOST, WHOLE = 'buoy-plugin.zip', 'buoy-plugins.txt', 2, 5 << 20, 50 << 20


# What everybody sees of it in the plaza: a new one is looked at first.
SEEN = {'name': '名字', 'author': '作者', 'about': '介绍', 'tags': '标签', 'cover': '封面'}


class No(Exception):
    """Why it is not taken, in words for its author."""


def get(url, most=1 << 20, api=False):
    head = {'User-Agent': 'buoy-plugins'}
    if api:
        head['Accept'] = 'application/vnd.github+json'
        if os.environ.get('GH_TOKEN'):
            head['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=60) as r:
        b = r.read(most + 1)
    if len(b) > most:
        raise No(f'文件超过 {most >> 20} MB')
    return b


def of(repo):
    """What GitHub says of a repository."""
    try:
        r = json.loads(get(f'{API}/repos/{repo}', api=True))
    except urllib.error.HTTPError as e:
        raise No('找不到这个仓库，或者它不公开') if e.code == 404 else e
    if r['private']:
        raise No('仓库不公开')
    return r


def owns(r, login):
    """Its owner, or named in a file that only those who may write there can have put in it."""
    if r['owner']['login'].lower() == login.lower():
        return True
    try:
        text = get(f"{API}/repos/{r['full_name']}/contents/{PROOF}", api=True)
        import base64
        names = base64.b64decode(json.loads(text)['content']).decode('utf-8', 'replace').split()
    except (urllib.error.HTTPError, KeyError):
        return False
    return login.lower() in (n.lstrip('@').lower() for n in names)


def release(repo):
    try:
        return json.loads(get(f'{API}/repos/{repo}/releases/latest', api=True))['tag_name']
    except urllib.error.HTTPError as e:
        raise No('还没有发布过版本') if e.code == 404 else e


def package(repo, tag, to):
    """Fetched and looked through by the program that every author has."""
    try:
        b = get(f'{SITE}/{repo}/releases/download/{urllib.request.quote(tag, safe="")}/{FILE}', MOST)
    except urllib.error.HTTPError as e:
        raise No(f'最新的 Release 里没有 {FILE}') if e.code == 404 else e
    to.parent.mkdir(parents=True, exist_ok=True)
    to.write_bytes(b)
    return b


def check(zip, old=None):
    r = subprocess.run([CHECK, 'check', str(zip), '--json', *([str(old)] if old else [])], capture_output=True, timeout=300)
    if r.returncode:
        raise No((r.stderr or r.stdout).decode('utf-8', 'replace').strip())
    return json.loads(r.stdout.decode('utf-8'))


def taken():
    return {f.stem: json.loads(f.read_text('utf-8')) for f in sorted((ROOT / 'plugins').glob('*.json'))}


def newest(id, of):
    return ROOT / 'packages' / id / of['versions'][0]['version'] / FILE


def number(v):
    return tuple(int(n) for n in (v + '.0').split('.')[:3])


def look(repo, out, there):
    """The newest release of a repository, if it is another than the one that is here. `new`: what it does that nobody has seen yet."""
    tag = release(repo)
    zip = out / FILE
    package(repo, tag, zip)
    about = check(zip)
    id, version = about['id'], about['version']
    if tag != 'v' + version:
        raise No(f'标签是 {tag}，插件的版本是 {version}')
    old, seen = there.get(id), []
    if old and old['repo'].lower() != repo.lower():
        raise No(f"id「{id}」已经是 {old['repo']} 的了，换一个")
    game = about['deeds']['game']
    if game:
        for other, o in there.items():
            if other != id and check(newest(other, o))['deeds']['game'] and check(newest(other, o))['deeds']['game'][0] == game[0]:
                raise No(f"游戏「{game[0]}」已经由「{other}」带来")
    if old:
        if about['sha256'] == old['versions'][0]['sha256']:
            return None
        if number(version) <= number(old['versions'][0]['version']):
            raise No(f"{version} 不比收录的 {old['versions'][0]['version']} 新")
        before = out / 'old.json'
        last = check(newest(id, old))
        before.write_text(json.dumps(last, ensure_ascii=False), 'utf-8')
        seen = [word for key, word in SEEN.items() if about[key] != last[key]]
        about = check(zip, before)
    return {'repo': repo, 'about': about, 'new': about.get('new') if old else about['deeds'], 'seen': seen}


def asked(body):
    """The repository in the form; what the form's own labels say is ours, the rest is not."""
    parts = re.split(r'^### (.+?)\s*$', body or '', flags=re.M)
    form = {k.strip(): v.strip() for k, v in zip(parts[1::2], parts[2::2])}
    m = re.fullmatch(r'(?:https?://)?(?:www\.)?github\.com/([A-Za-z0-9-]{1,39})/([A-Za-z0-9._-]{1,100}?)(?:\.git)?/?', form.get('GitHub 仓库地址', ''))
    if not m or not m[2].strip('.'):
        raise No('仓库地址要写成 https://github.com/名字/仓库')
    if not re.match(r'- \[[xX]\] ', form.get('确认', '')):
        raise No('要勾选「确认」才能收录')
    return f'{m[1]}/{m[2]}'


def ask(event, out):
    issue = json.loads(pathlib.Path(event).read_text('utf-8'))['issue']
    result = {'issue': issue['number'], 'all': [], 'no': None}
    try:
        r = of(asked(issue['body']))
        if not owns(r, issue['user']['login']):
            raise No(f"你不是 {r['full_name']} 的所有者。请在仓库根目录放一个 {PROOF}，写上你的用户名 {issue['user']['login']}")
        found = look(r['full_name'], out / '0', taken())
        if not found:
            raise No('这个版本已经收录了')
        result['all'].append(found)
    except No as e:
        result['no'] = str(e)
    write(out, result)


def renew(out):
    there, result = taken(), {'issue': None, 'all': [], 'no': None}
    for n, (id, t) in enumerate(there.items()):
        try:
            r = of(t['repo'])
            # Another may have the name now, or it was given away.
            if r['full_name'].lower() != t['repo'].lower():
                raise No(f"仓库搬到了 {r['full_name']}")
            found = look(t['repo'], out / str(n), there)
            if found and found['about']['id'] != id:
                raise No('新版换了 id')
            if found:
                result['all'].append(found)
        except (No, urllib.error.URLError, subprocess.SubprocessError, OSError) as e:
            print(f'{id}: {e}', file=sys.stderr)
    write(out, result)


def write(out, result):
    out.mkdir(parents=True, exist_ok=True)
    for n, a in enumerate(result['all']):
        a['zip'] = next(str(p.relative_to(out)).replace('\\', '/') for p in out.glob('*/' + FILE) if hash_of(p) == a['about']['sha256'])
    (out / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), 'utf-8')


def hash_of_bytes(b):
    return hashlib.sha256(b).hexdigest()


def hash_of(p):
    return hash_of_bytes(p.read_bytes())


def block(text, most=1500):
    """As it is, and nothing in it speaks to GitHub: no name is called, no link made."""
    return '```text\n' + text[:most].replace('```', "'''") + '\n```'


def says(a):
    d, about = a['new'] or {}, a['about']
    line = lambda name, all: f"{name}：{'、'.join(all)}" if all else None
    keys = [' '.join(k) for k in d.get('keys', [])]
    game = d.get('game')
    lines = [f"{about['name']} {about['version']}，{about.get('author') or '没有写作者'}", about.get('about'), line('标签', about['tags']), line('换了', a['seen']), f"接口 {about['interface']}，{about['size']} 字节",
             line('按键', keys), line('下载地址', d.get('from')), line('读', d.get('reads')), line('写', d.get('gives')), line('在哪运行', d.get('awake')),
             game and f"带来游戏 {game[0]}，窗口 {'、'.join(game[1])}", line('文件', [f'{n} {s}' for n, s in about['files'].items()])]
    return block('\n'.join(l for l in lines if l), 6000)


def take(out, n=0):
    """Tells the workflow, by the file `GITHUB_OUTPUT`: `how` is `no`, `none`, `ask` (somebody has to look) or `now`."""
    result = json.loads((out / 'result.json').read_text('utf-8'))
    tell = lambda **all: [print(f'{k}={v}', file=open(os.environ.get('GITHUB_OUTPUT', os.devnull), 'a', encoding='utf-8')) or print(f'{k}={v}') for k, v in all.items()]
    text = out / 'say.md'
    if result['no']:
        text.write_text('没有通过检查：\n\n' + block(result['no']) + '\n\n改好后编辑一下这个申请，会重新检查。\n', 'utf-8')
        return tell(how='no')
    if not result['all']:
        return tell(how='none')
    a = result['all'][n]
    about = a['about']
    id, version = about['id'], about['version']
    # Both become names of files; buoy-dev has looked at them, and that ran beside what strangers made.
    if not re.fullmatch(r'[a-z0-9_-]{1,64}', id) or not re.fullmatch(r'\d+(\.\d+){1,2}', version) or not re.fullmatch(r'[\w.-]+/[\w.-]+', a['repo'], re.A):
        raise SystemExit('names that are none')
    zip = out / a['zip']
    if hash_of(zip) != about['sha256']:
        raise SystemExit('another file')
    file, folder = ROOT / 'plugins' / f'{id}.json', ROOT / 'packages' / id
    first = not file.exists()
    old = {'repo': a['repo'], 'phone': False, 'versions': []} if first else json.loads(file.read_text('utf-8'))
    # Is it what its author hands out? Only compared, never opened.
    try:
        same = hash_of_bytes(get(f"{SITE}/{a['repo']}/releases/download/v{version}/{FILE}", MOST)) == about['sha256']
    except (No, urllib.error.HTTPError):
        same = False
    if not same:
        text.write_text('Release 里的文件在检查之后变了。编辑一下这个申请，会重新检查。\n', 'utf-8')
        return tell(how='no')
    odd = [] if first else [w for w, is_so in ((f"仓库从 {old['repo']} 换成了 {a['repo']}", old['repo'].lower() != a['repo'].lower()),
                                               (f"不比收录的 {old['versions'][0]['version']} 新", number(version) <= number(old['versions'][0]['version']))) if is_so]
    how = 'ask' if first or odd or a['new'] or a['seen'] else 'now'
    versions = [{'version': version, 'sha256': about['sha256']}] + [v for v in old['versions'] if v['version'] != version]
    for v in versions[KEEP:]:
        shutil.rmtree(folder / v['version'], ignore_errors=True)
    (folder / version).mkdir(parents=True, exist_ok=True)
    shutil.copyfile(zip, folder / version / FILE)
    file.write_text(json.dumps({'repo': a['repo'], 'phone': old['phone'], 'versions': versions[:KEEP]}, ensure_ascii=False, indent=2) + '\n', 'utf-8', newline='\n')
    size = sum(p.stat().st_size for p in ROOT.rglob('*') if p.is_file() and '.git' not in p.relative_to(ROOT).parts and p.name != 'buoy-dev.exe' and out.resolve() not in p.resolve().parents)
    if size > WHOLE:
        raise SystemExit(f'{size >> 20} MB: jsDelivr hands out no repository above 50 MB')
    head = '第一次收录' if first else '，'.join(odd) or '这一版变了的' if how == 'ask' else '按键、下载地址、事实、游戏和封面都没有变'
    text.write_text(f"{SITE}/{a['repo']}\n\n{head}：\n\n{says(a)}\n\n按 [审查要点](../blob/main/审查要点.md) 看过再合并。\n" + (f"\nCloses #{result['issue']}\n" if result['issue'] else ''), 'utf-8')
    tell(how=how, branch=f'take/{id}-{version}', title=f"{'收录' if first else '更新'} {id} {version}")


if __name__ == '__main__':
    {'ask': lambda: ask(sys.argv[2], pathlib.Path(sys.argv[3])), 'renew': lambda: renew(pathlib.Path(sys.argv[2])), 'take': lambda: take(pathlib.Path(sys.argv[2]), *map(int, sys.argv[3:]))}[sys.argv[1]]()
