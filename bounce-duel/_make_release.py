# -*- coding: utf-8 -*-
"""在 GitHub 上创建 v3.4.9 发行版，并上传单文件 HTML"""
import io
import json
import os
import sys
import urllib.error
import urllib.request

# 不要把 token 写进仓库：GitHub 的 secret scanning 会直接拦下整个 push
TOK = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN') or ''
if not TOK:
    sys.exit('请先设置环境变量 GITHUB_TOKEN（需要 repo 权限）')
REPO = 'Yang1yangcz/bunny-vs-slime'
TAG = 'v3.4.10'
NAME = 'v3.4.10 · 兔子 vs 史莱姆 vs 摇摆鸭 vs 苹果'
BASE = os.path.dirname(os.path.abspath(__file__))
BODY_PATH = os.path.join(BASE, '_release_body.md')
ASSET = os.path.join(BASE, 'duel-live.html')


def api(method, path, data=None, ctype='application/json', raw=None):
    url = 'https://api.github.com' + path
    if path.startswith('http'):
        url = path
    body = None
    if raw is not None:
        body = raw
    elif data is not None:
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header('Authorization', 'token ' + TOK)
    req.add_header('Accept', 'application/vnd.github+json')
    req.add_header('Content-Type', ctype)
    req.add_header('User-Agent', 'workbuddy-release')
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.status, json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')


def main():
    body = io.open(BODY_PATH, encoding='utf-8').read()
    print('release body: %d 字' % len(body))

    # 1) 看看这个 tag 是不是已经有 release
    st, r = api('GET', '/repos/%s/releases/tags/%s' % (REPO, TAG))
    if st == 200:
        print('已存在 release id=%s，改为更新' % r['id'])
        st, r = api('PATCH', '/repos/%s/releases/%s' % (REPO, r['id']),
                    {'name': NAME, 'body': body, 'tag_name': TAG,
                     'draft': False, 'prerelease': False, 'make_latest': 'true'})
        if st != 200:
            print('更新失败', st, r)
            return 1
        rel = r
    else:
        st, r = api('POST', '/repos/%s/releases' % REPO, {
            'tag_name': TAG,
            'name': NAME,
            'body': body,
            'draft': False,
            'prerelease': False,
            'make_latest': 'true',
        })
        if st not in (200, 201):
            print('创建失败', st, r)
            return 1
        rel = r

    print('release: %s' % rel['html_url'])
    print('assets_url:', rel['assets_url'])

    # 2) 已有同名 asset 先删掉（重复上传会 422）
    st, assets = api('GET', rel['assets_url'])
    if st == 200 and isinstance(assets, list):
        for a in assets:
            if a['name'] == os.path.basename(ASSET):
                api('DELETE', '/repos/%s/releases/assets/%s' % (REPO, a['id']))
                print('删掉旧 asset:', a['name'])

    # 3) 上传单文件
    name = os.path.basename(ASSET)
    data = io.open(ASSET, 'rb').read()
    print('上传 %s（%.1f MB）…' % (name, len(data) / 1024.0 / 1024.0))
    url = 'https://uploads.github.com/repos/%s/releases/%s/assets?name=%s' % (REPO, rel['id'], name)
    st, r = api('POST', url, raw=data, ctype='text/html')
    if st in (200, 201):
        print('上传成功: %s' % r['browser_download_url'])
        print('大小: %.2f MB' % (r['size'] / 1024.0 / 1024.0))
    else:
        print('上传失败', st, r)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
