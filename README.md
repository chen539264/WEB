# 健身饮食指南 · Streamlit 版

把原来 ASP.NET WebForms 那套功能，用 Python + Streamlit 重写成一个可以直接部署到
Streamlit Community Cloud 的版本。

> **注意**：Streamlit 不能运行 ASP.NET，这是**同一套功能的 Python 重实现**，
> 不是原来那个 VS 项目的替代品。评分如果要看「VS + 母版页」，请分别提交。

## 功能

| 页面 | 功能 |
|------|------|
| 首页 | 轮播图 + 两个功能入口卡片 |
| 热量查询 | 下拉选食物 → 查询；结果**累积**在页面上，每行 × 可单独移除（不动数据库） |
| 我的食谱 | 新增 / 修改 / 删除自己的食谱记录（真删库，带二次确认） |

下拉框里既有 **35 条预设食物**，也会出现**你自己在「我的食谱」里加的食物**（带「（我的）」标记）。

## 文件说明

```
app.py                 Streamlit 界面与交互逻辑
db.py                  数据层：建表、初始化、增删改查（纯 sqlite3，不依赖 Streamlit）
requirements.txt       依赖
.streamlit/config.toml 主题配色（米白底、墨绿强调）
images/                首页图片
fitness.db             SQLite 数据库（首次运行自动生成，已被 .gitignore 忽略）
```

## 本地运行

```bash
pip install -r requirements.txt
streamlit run app.py
```

浏览器会自动打开 http://localhost:8501

## 部署到 Streamlit Community Cloud

1. **把代码推到 GitHub**

   ```bash
   git init
   git add .
   git commit -m "fitness diet guide"
   git branch -M main
   git remote add origin https://github.com/你的用户名/仓库名.git
   git push -u origin main
   ```

   注意 `fitness.db` 不会被提交（在 `.gitignore` 里），云端首次运行时会自动重建。

2. **打开 https://share.streamlit.io** ，用 GitHub 账号登录

3. 点 **New app** →
   - Repository：选刚推的仓库
   - Branch：`main`
   - Main file path：`app.py`

4. 点 **Deploy**，等 1~2 分钟即可拿到公网地址。

## 关于数据

- 用的是 SQLite 单文件数据库，**不需要额外配置数据库服务**，这是选它的原因：
  Streamlit Cloud 上连不到 SQL Server。
- 云端容器的文件系统是临时的：**重新部署 / 应用休眠重启后，`fitness.db` 会重置**，
  回到「35 条预设 + 2 条示例」的初始状态。演示够用。
- 如果想持久保存数据，可以换成 Supabase、Turso 等云数据库，改 `db.py` 里的几个函数即可。

## 和 ASP.NET 版的关系

- 字段、表结构、`IsPreset` 标记、查询逻辑都一一对应
- 只是把 `System.Data.SqlClient` 换成了 Python 的 `sqlite3`
- 界面从「表格布局 + 母版页」换成了 Streamlit 的组件式布局，视觉上尽量贴近原来的米白配色
