#!/usr/bin/env python3
"""hanmiro.cn 빌드 — cn/src/ 간체 페이지(hanmiro.kr/zh/ 번체와 별개)를 중국 본토 서버용 정적 사이트로 변환.

사용: python3 cn/build.py   →  dist-cn/ 폴더와 dist-cn.tar.gz 생성

변환 내용
- cn/src/*.html 을 사이트 루트로 (/zh/about → /about)
- 중국에서 막히는 Google Fonts·Google 태그 제거, Archivo 글꼴은 자체 호스팅,
  중국어 글꼴은 기기 기본 글꼴(PingFang SC / Microsoft YaHei)
- KO·EN·日本語 버튼은 hanmiro.kr 로 연결
- canonical·og 주소를 hanmiro.cn 으로
- 하단에 ICP 备案 번호(工信部 링크) 표시
- 페이지에서 쓰는 이미지만 복사
"""
import os, re, shutil, tarfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'dist-cn')
CN = 'https://hanmiro.cn'
KR = 'https://hanmiro.kr'
ICP = '鲁ICP备2026070474号-1'
PAGES = ['index', 'about', 'chicken', 'products', 'oem', 'cases', 'contact']

FONT_CSS = '<style>' + ''.join(
    "@font-face{font-family:'Archivo';font-style:normal;font-weight:%d;font-display:swap;"
    "src:url(/assets/fonts/archivo-latin-%d-normal.woff2) format('woff2')}" % (w, w)
    for w in (500, 600, 700, 800)) + '</style>'

CONTACT_CARD = (
    '<div data-reveal="" class="card" style="padding: 44px; display: flex; flex-direction: column; gap: 26px">'
    '<h2 style="margin: 0; font-size: 28px; font-weight: 700">合作流程</h2>'
    '<p style="margin: 0; color: var(--sub); line-height: 1.8">请通过微信或电话联系我们。'
    '告诉我们菜品、目标口味、门店数量或预计用量，我们会尽快回复并安排样品。</p>'
    '<ol style="margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 18px">'
    + ''.join(
        '<li style="display: flex; gap: 16px; align-items: flex-start">'
        '<span style="flex: none; width: 32px; height: 32px; border-radius: 999px; background: var(--surface); '
        'display: flex; align-items: center; justify-content: center; font-weight: 700; color: var(--red, #c8102e)">%d</span>'
        '<div><div style="font-weight: 700; font-size: 17px">%s</div>'
        '<div style="color: var(--sub); font-size: 14px; margin-top: 4px; line-height: 1.7">%s</div></div></li>' % (i + 1, h, d)
        for i, (h, d) in enumerate([
            ('联系咨询', '微信扫码或电话联系，说明菜品与需求'),
            ('需求确认', '确认口味方向、规格包装与预计用量'),
            ('样品试用', '根据需求寄送样品，门店试做反馈'),
            ('报价下单', '确认配方与价格后签约，稳定供货'),
        ]))
    + '</ol></div>')

GA = '鲁公网安备37108202000775号'
GA_CODE = '37108202000775'
# 公安备案 아이콘(/assets/img/beian.png)은 zip에 넣지 않고 서버에서 따로 받아 둠 (宝塔 远程下载)
# ⚠ 배포 때 서버의 assets 폴더를 통째로 지우지 말 것 — beian.png가 함께 지워짐 (2026-12-21 한 번 발생, 백업에서 복구)
_A = 'style="color:var(--mute);text-decoration:none"'
ICP_HTML = ('<div style="width:100%;display:flex;flex-wrap:wrap;justify-content:center;align-items:center;'
            'gap:4px 16px;font-size:12px;padding-top:8px">'
            '<a href="https://beian.miit.gov.cn/" target="_blank" rel="noopener" ' + _A + '>' + ICP + '</a>'
            '<a href="https://beian.mps.gov.cn/#/query/webSearch?code=' + GA_CODE + '" target="_blank" rel="noreferrer" '
            'style="color:var(--mute);text-decoration:none;display:inline-flex;align-items:center;gap:4px">'
            '<img src="/assets/img/beian.png" alt="" width="14" height="15" style="display:block">' + GA + '</a></div>')


# 원어민 현지화 점검(2026-12-22) 반영: 간체(cn)·번체(zh) 문구 교정
CN_FIX = [
    ('请留下配方或期望的口味方向、预估数量与交货时程，产品开发负责人将与您联系。',
     '请通过微信或电话告诉我们配方或期望的口味方向、预估数量与交货时间，产品开发负责人将与您联系。'),
    ('索采样品', '索取样品'),
    ('雪花奶酪', '雪花切达芝士'),
    ('在线咨询', '立即咨询'),
    ('交货时程', '交货时间'),
    ('主要生产品项', '主要产品'),
    ('依品牌・品项升级配方', '按品牌与品类升级配方'),
    ('条件依品项与数量而异', '条件视品类与数量而定'),
    ('完整品项', '完整产品'),
    ('依项目另议', '按项目协商'),
    ('例）', '如：'),
    ('目前供应中的代表产品', '目前供应中的主打产品'),
    ('代表炸鸡酱', '招牌炸鸡酱'),
    ('我们以样品为您呈现。', '我们将为您提供样品与方案。'),
    ('炸鸡菜单食谱', '炸鸡应用食谱'),
    ('韩餐酱系列', '韩式酱料系列'),
    ('・', '·'),
]
ZH_FIX = [
    ('例）', '例：'),
    ('代表炸雞醬', '招牌炸雞醬'),
    ('我們以樣品為您呈現。', '我們將為您提供樣品與方案。'),
    ('炸雞菜單食譜', '炸雞應用食譜'),
    ('・', '·'),
]


def convert(html):
    # Google 태그(gtag) 제거
    html = re.sub(r'<script async src="https://www\.googletagmanager\.com/[^"]*"></script>\s*', '', html)
    html = re.sub(r'<script>window\.dataLayer=.*?</script>\s*', '', html, flags=re.S)
    # Google Fonts 제거 → 자체 글꼴
    html = re.sub(r'<link rel="preconnect" href="https://fonts\.googleapis\.com">'
                  r'<link rel="preconnect" href="https://fonts\.gstatic\.com" crossorigin>\s*', '', html)
    html = re.sub(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com/[^"]*">', FONT_CSS, html)
    # 중국어 글꼴: 기기 기본 글꼴 우선
    cjk = "'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'Noto Sans SC', 'Source Han Sans SC'"
    html = html.replace("'Noto Sans SC', 'IBM Plex Sans KR', system-ui, sans-serif", cjk + ", system-ui, sans-serif")
    html = html.replace("'Noto Sans SC', sans-serif", cjk + ", sans-serif")
    html = html.replace("'Archivo', sans-serif", "'Archivo', 'Helvetica Neue', Arial, sans-serif")
    html = html.replace("'Archivo',sans-serif", "'Archivo','Helvetica Neue',Arial,sans-serif")
    # 문의 양식 제거 (2026-12-17 결정): 해외 서비스(formsubmit)로 개인정보가 나가지 않게 위챗·전화·메일 안내로 바꿈
    html = re.sub(r'<div data-reveal(?:="")? class="card" style="padding: 44px; display: flex; flex-direction: column; gap: 22px">\s*'
                  r'<h2[^>]*>在线留言</h2>.*?(?=\s*<div id="channels")', CONTACT_CARD, html, flags=re.S)
    html = html.replace('欢迎留言或微信咨询', '欢迎微信或电话咨询')
    html = html.replace('<a href="#form">在线留言</a>', '<a href="#form">合作流程</a>')
    # hanmiro.cn 은 중국어만: 언어 버튼과 다른 언어 hreflang 제거 (2026-12-16 결정)
    html = re.sub(r'<div class="lang"[^>]*>.*?</div>', '<div style="margin-left: auto"></div>', html, flags=re.S)
    html = re.sub(r'<link rel="alternate" hreflang="[^"]*" href="[^"]*">\s*', '', html)
    # (아래는 혹시 남은 다른 언어 링크용) 다른 언어 → hanmiro.kr
    html = re.sub(r'href="/(en|ja)/([^"]*)"', lambda m: 'href="%s/%s/%s"' % (KR, m.group(1), m.group(2)), html)
    html = re.sub(r'href="/"(\s+style="text-decoration: none; padding: 6px 10px)', r'href="%s/"\1' % KR, html)
    # 중국어 페이지 내부 링크 /zh/... → /...
    html = re.sub(r'(href|src)="/zh/', r'\1="/', html)
    html = re.sub(r'href="/zh"', 'href="/"', html)
    # canonical·hreflang·og
    html = html.replace('"https://hanmiro.kr/zh/', '"%s/' % CN)
    html = html.replace('content="https://hanmiro.kr/assets/', 'content="%s/assets/' % CN)
    # ICP 备案 표시 (footer 끝)
    html = re.sub(r'(\s*</div>\s*</footer>)', lambda m: ICP_HTML + m.group(1), html)
    # 원어민 현지화 점검 반영 (2026-12-22)
    for a, b in CN_FIX:
        html = html.replace(a, b)
    return html


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    used = set(['assets/hm.js', 'assets/favicon.png', 'assets/apple-touch-icon.png'])
    for p in PAGES:
        src = open(os.path.join(ROOT, 'cn', 'src', p + '.html'), encoding='utf-8').read()
        out = convert(src)
        for a in re.findall(r'/(assets/[^"\'?)\s]+)', out):
            used.add(a)
        open(os.path.join(OUT, p + '.html'), 'w', encoding='utf-8').write(out)
    # 404
    open(os.path.join(OUT, '404.html'), 'w', encoding='utf-8').write(
        '<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=/">'
        '<title>韩味乐</title><a href="/">返回首页</a>')
    for a in sorted(used):
        s = os.path.join(ROOT, a)
        if os.path.isfile(s):
            d = os.path.join(OUT, a)
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(s, d)
    fd = os.path.join(OUT, 'assets', 'fonts')
    os.makedirs(fd, exist_ok=True)
    for f in os.listdir(os.path.join(ROOT, 'cn', 'fonts')):
        shutil.copy2(os.path.join(ROOT, 'cn', 'fonts', f), fd)
    open(os.path.join(OUT, 'robots.txt'), 'w').write('User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n' % CN)
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        ''.join('  <url><loc>%s/%s</loc></url>\n' % (CN, '' if p == 'index' else p) for p in PAGES) + '</urlset>\n')
    tgz = os.path.join(ROOT, 'dist-cn.tar.gz')
    with tarfile.open(tgz, 'w:gz') as t:
        t.add(OUT, arcname='hanmiro.cn')
    print('pages', len(PAGES), 'assets', len(used), '→', tgz, os.path.getsize(tgz) // 1024, 'KB')


if __name__ == '__main__':
    main()
