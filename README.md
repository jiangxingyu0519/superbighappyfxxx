# 大乐透 6+2 推荐 · 手机网页版

把这个文件夹部署到 GitHub Pages 后，微信里点开链接就能看到当期推荐号，
与电脑端「大乐透选号.bat」显示的号码完全一致，每期开奖后自动更新。

## 部署步骤（只需做一次，约 5 分钟）

1. 打开 https://github.com 注册账号（用邮箱即可，已有账号直接登录）。
2. 点右上角 `+` → `New repository`：
   - 名字填 `dlt`（也可以叫别的）
   - 选 **Public**（必须公开，否则免费 Pages 不能用）
   - 不用勾选 README，直接点 Create repository。
3. 在仓库页面点 `Add file` → `Upload files`，
   把**本文件夹里的全部内容**拖进去（index.html、update.py、data.json、
   README.md，以及 **.github 文件夹**，它里面是自动更新配置，必须一起上传），
   然后点绿色 `Commit changes`。
4. 仓库 `Settings` → 左侧 `Pages`：
   - Source 选 **Deploy from a branch**
   - Branch 选 **main**，目录保持 **/(root)**，点 Save。
5. 等 1~2 分钟，访问 `https://你的用户名.github.io/dlt/` 就能看到推荐页。
6. 把这个链接发到微信「文件传输助手」并收藏，以后在微信里点开就能看。

## 之后不用再管

- `.github/workflows/update.yml` 会让 GitHub 每 30 分钟自动抓取最新开奖、
  更新推荐号码（公共仓库免费）。开奖日晚上页面会自动换成下一期推荐。
- 想立即更新：仓库 `Actions` 页 → 左侧「更新开奖数据」→ `Run workflow`。
- 前区算法与电脑端相同：以下一期期号为随机种子，同一期任何设备号码一致。

## 文件说明

| 文件 | 作用 |
|---|---|
| index.html | 手机端页面（微信里打开的这个） |
| data.json  | 推荐号码数据，由自动任务更新 |
| update.py  | 抓取开奖、计算推荐号的脚本（与电脑端算法一致） |
| .github/workflows/update.yml | 每 30 分钟自动更新的配置 |
