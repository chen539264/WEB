"""
健身饮食指南 —— Streamlit 版

本地运行：  streamlit run app.py
数据存储：  同目录下的 fitness.db（SQLite，首次运行自动建表并写入预设数据）
"""

import os

import streamlit as st

import db

APP_DIR = os.path.dirname(os.path.abspath(__file__))
BANNER = os.path.join(APP_DIR, "images", "banner-01.png")

st.set_page_config(page_title="健身饮食指南", page_icon="🥗", layout="wide")

# ---------------------------------------------------------------- 全局样式
st.markdown(
    """
    <style>
    .stApp { background-color: #F5F5F3; }
    .block-container { max-width: 1180px; padding-top: 2rem; }
    .section-title {
        font-family: "黑体", "Microsoft YaHei", sans-serif;
        font-size: 28px;
        font-weight: bold;
        color: #000000;
        margin: 24px 0 4px 0;
        border-top: 1px solid #CCCCCC;
        padding-top: 12px;
    }
    .sub-text {
        font-family: "微软雅黑", "Microsoft YaHei", sans-serif;
        font-size: 15px;
        color: #555555;
    }
    div.stButton > button { border-radius: 2px; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def _prepare_database():
    db.init_db()
    return True


_prepare_database()

NAV_ITEMS = ["首页", "饮食计划", "运动指南", "热量查询", "我的食谱"]
LINKED = {"首页", "热量查询", "我的食谱"}

if "page" not in st.session_state:
    st.session_state.page = "首页"
if "query_rows" not in st.session_state:
    st.session_state.query_rows = []


def go(page_name):
    st.session_state.page = page_name
    st.rerun()


# ---------------------------------------------------------------- 顶部导航
nav_cols = st.columns(len(NAV_ITEMS))
for col, item in zip(nav_cols, NAV_ITEMS):
    if item in LINKED:
        is_current = st.session_state.page == item
        if col.button(item, key="nav_" + item,
                      type="primary" if is_current else "secondary",
                      use_container_width=True):
            go(item)
    else:
        if col.button(item, key="nav_" + item, use_container_width=True):
            st.toast("该页面暂未开放")


# ================================================================ 首页
def render_home():
    if os.path.exists(BANNER):
        st.image(BANNER, use_container_width=True)

    st.markdown('<div class="section-title">功能入口</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-text">点击下面的按钮进入对应功能页面</div>',
                unsafe_allow_html=True)

    col_left, col_right = st.columns(2)

    with col_left:
        with st.container(border=True):
            st.markdown("#### 热量查询")
            st.markdown('<div class="sub-text">选择食物和分量，查看营养热量参考</div>',
                        unsafe_allow_html=True)
            st.write("")
            if st.button("进入热量查询", type="primary", key="go_query",
                         use_container_width=True):
                go("热量查询")

    with col_right:
        with st.container(border=True):
            st.markdown("#### 我的食谱")
            st.markdown('<div class="sub-text">记录每日饮食，管理自己的食谱</div>',
                        unsafe_allow_html=True)
            st.write("")
            if st.button("进入我的食谱", type="primary", key="go_recipe",
                         use_container_width=True):
                go("我的食谱")


# ================================================================ 热量查询
RESULT_COLS = [2.0, 1.0, 1.0, 1.6, 1.2, 1.0, 0.6]
RESULT_HEAD = ["食物名称", "分量", "热量", "碳水化合物", "蛋白质", "脂肪", ""]


def render_query():
    st.markdown('<div class="section-title">热量查询</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-text">选择食物和分量，查看营养热量参考'
                '（预设食物和你在「我的食谱」里加的都查得到）</div>',
                unsafe_allow_html=True)

    items = db.list_food_names()
    labels = ["--选择食物--"] + [text for text, _ in items]

    pick = st.selectbox("选择食物", labels, key="food_pick", label_visibility="collapsed")

    if st.button("点击查询", type="primary", key="btn_query"):
        index = labels.index(pick)
        if index == 0:
            st.warning("请先选择一个食物")
        else:
            target = items[index - 1][1]
            found = db.query_by_name(target)

            if not found:
                st.info("没有查到「%s」的热量数据" % target)
            else:
                existed = {r["FoodId"] for r in st.session_state.query_rows}
                added = 0
                for row in found:
                    if row["FoodId"] not in existed:
                        st.session_state.query_rows.append(row)
                        added += 1

                if added:
                    st.success("已添加 %d 条，当前共 %d 条"
                               % (added, len(st.session_state.query_rows)))
                else:
                    st.info("「%s」已经在结果里了" % target)

    rows = st.session_state.query_rows

    if not rows:
        st.markdown("**查询结果将显示在这里**")
        return

    st.markdown("---")
    st.caption("当前共 %d 条，点右侧 × 可以把这一条从清单里移除（不影响数据库）"
               % len(rows))

    head = st.columns(RESULT_COLS)
    for col, text in zip(head, RESULT_HEAD):
        col.markdown("**%s**" % text)

    for i, row in enumerate(list(rows)):
        cells = st.columns(RESULT_COLS)
        cells[0].write(row["FoodName"])
        cells[1].write(row["Portion"])
        cells[2].write(row["Calorie"])
        cells[3].write(row["Carbohydrate"])
        cells[4].write(row["Protein"])
        cells[5].write(row["Fat"])
        if cells[6].button("×", key="rm_%d_%d" % (i, row["FoodId"]),
                           help="从清单移除这一条"):
            st.session_state.query_rows.pop(i)
            st.rerun()


# ================================================================ 我的食谱
RECIPE_COLS = [2.0, 1.0, 1.0, 1.6, 1.2, 1.0, 0.9, 0.9]
RECIPE_HEAD = ["食物名称", "分量", "热量", "碳水化合物", "蛋白质", "脂肪", "", ""]

FORM_KEYS = {
    "f_name": "",
    "f_portion": "",
    "f_calorie": 0.0,
    "f_carb": 0.0,
    "f_protein": 0.0,
    "f_fat": 0.0,
}


def apply_form(record):
    """在控件创建之前调用，用来回填或清空表单。"""
    if record:
        st.session_state["f_name"] = record["FoodName"]
        st.session_state["f_portion"] = record["Portion"]
        st.session_state["f_calorie"] = float(record["Calorie"])
        st.session_state["f_carb"] = float(record["Carbohydrate"])
        st.session_state["f_protein"] = float(record["Protein"])
        st.session_state["f_fat"] = float(record["Fat"])
    else:
        for key, value in FORM_KEYS.items():
            st.session_state[key] = value


def render_recipe():
    st.markdown('<div class="section-title">我的食谱</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-text">左边填写数据点「点击插入」；右边可以对已有记录修改或删除</div>',
                unsafe_allow_html=True)

    # 表单状态统一在这里处理，必须早于任何输入控件
    if st.session_state.get("_form_action") == "reset":
        st.session_state["_form_action"] = None
        st.session_state["_edit_id"] = None
        apply_form(None)
    elif st.session_state.get("_form_action") == "edit":
        st.session_state["_form_action"] = None
        apply_form(st.session_state.get("_edit_record"))

    editing_id = st.session_state.get("_edit_id")

    left, right = st.columns([1, 1.9])

    # ---- 右：记录列表（先执行，按钮才能影响左边表单） ----
    with right:
        records = db.list_recipes()

        if not records:
            st.info("还没有自己的食谱记录，在左边填一条试试")
        else:
            st.caption("当前共 %d 条" % len(records))

            head = st.columns(RECIPE_COLS)
            for col, text in zip(head, RECIPE_HEAD):
                col.markdown("**%s**" % text)

            for row in records:
                rid = row["FoodId"]
                cells = st.columns(RECIPE_COLS)
                cells[0].write(row["FoodName"])
                cells[1].write(row["Portion"])
                cells[2].write(row["Calorie"])
                cells[3].write(row["Carbohydrate"])
                cells[4].write(row["Protein"])
                cells[5].write(row["Fat"])

                if cells[6].button("修改", key="edit_%d" % rid):
                    st.session_state["_edit_record"] = db.get_food(rid)
                    st.session_state["_edit_id"] = rid
                    st.session_state["_form_action"] = "edit"
                    st.session_state["_pending_delete"] = None
                    st.rerun()

                if cells[7].button("删除", key="del_%d" % rid):
                    st.session_state["_pending_delete"] = rid
                    st.rerun()

            pending = st.session_state.get("_pending_delete")
            if pending:
                target = db.get_food(pending)
                if target:
                    st.warning("确定删除「%s / %s」吗？删除后不可恢复。"
                               % (target["FoodName"], target["Portion"]))
                    ok_col, no_col = st.columns(2)
                    if ok_col.button("确认删除", type="primary", key="confirm_del"):
                        db.delete_food(pending)
                        st.session_state["_pending_delete"] = None
                        if st.session_state.get("_edit_id") == pending:
                            st.session_state["_form_action"] = "reset"
                        st.toast("已删除 1 条记录")
                        st.rerun()
                    if no_col.button("取消", key="cancel_del"):
                        st.session_state["_pending_delete"] = None
                        st.rerun()

    # ---- 左：新增 / 修改表单 ----
    with left:
        st.markdown("**填写数据**")

        if editing_id:
            st.caption("正在修改编号 %d 的记录，改完点「保存修改」" % editing_id)

        with st.form("recipe_form"):
            st.text_input("食物名称", key="f_name")
            st.text_input("分量", key="f_portion", placeholder="如 100g")
            st.number_input("热量 (kcal)", min_value=0.0, step=1.0, key="f_calorie")
            st.number_input("碳水化合物 (g)", min_value=0.0, step=0.1, key="f_carb")
            st.number_input("蛋白质 (g)", min_value=0.0, step=0.1, key="f_protein")
            st.number_input("脂肪 (g)", min_value=0.0, step=0.1, key="f_fat")

            submitted = st.form_submit_button(
                "保存修改" if editing_id else "点击插入", type="primary")

        if submitted:
            name = st.session_state["f_name"].strip()

            if not name:
                st.error("食物名称不能为空")
            else:
                values = (
                    name,
                    st.session_state["f_portion"].strip(),
                    float(st.session_state["f_calorie"]),
                    float(st.session_state["f_carb"]),
                    float(st.session_state["f_protein"]),
                    float(st.session_state["f_fat"]),
                )

                if editing_id:
                    db.update_food(editing_id, *values)
                    st.toast("已保存修改")
                else:
                    db.insert_food(*values)
                    st.toast("已添加 1 条记录")

                st.session_state["_form_action"] = "reset"
                st.rerun()


# ================================================================ 路由
if st.session_state.page == "首页":
    render_home()
elif st.session_state.page == "热量查询":
    render_query()
elif st.session_state.page == "我的食谱":
    render_recipe()
else:
    render_home()

st.markdown("---")
st.markdown(
    '<div style="text-align:center;font-family:微软雅黑;color:#888;padding:12px 0;">'
    '均衡饮食 · 规律运动 · 健康生活</div>',
    unsafe_allow_html=True,
)
