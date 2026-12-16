# hanmiro.kr

한미로 · 韩味乐 공식 웹사이트 (한국어 / English / 中文 / 日本語)

- 정적 HTML 사이트 — Cloudflare Pages로 배포 (빌드 명령 없음, 출력 폴더 `/`)
- URL: `/` 한국어 · `/en/` English · `/zh/` 中文 · `/ja/` 日本語
- 이미지: `assets/img/` · 화면 동작(탭, 모바일 메뉴, 문의 폼): `assets/hm.js`
- 문의 폼: FormSubmit(formsubmit.co)으로 전송
  - 한국어·영어·일본어·중국어 모두 → info@hanmiro.kr
  - 처음 한 번 받는 메일에서 **Activate Form**을 눌러야 이후 문의가 들어옵니다.

수정은 Claude에게 요청하면 이 저장소에 반영되고, Cloudflare Pages가 자동으로 다시 배포합니다.

## hanmiro.cn (중국 본토 서버)

- 중국어 페이지(`zh/`)를 중국 서버용으로 변환: `python3 cn/build.py` → `dist-cn.tar.gz`
  - Google Fonts·Google 태그 제거, 하단에 ICP 备案 번호, KO·EN·日本語 버튼은 hanmiro.kr로 연결
- 腾讯云 轻量应用服务器에 올리기: `sudo bash deploy.sh dist-cn.tar.gz` (DNS 연결 후 `ssl` 붙이면 https)
