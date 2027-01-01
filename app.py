# -*- coding: utf-8 -*-
"""
学生信息管理系统
郑州轻工业大学《信息系统与数据库》课程设计
技术栈：Python + Streamlit + MySQL(pymysql)
运行：streamlit run app.py
"""
import streamlit as st
import pymysql
import pandas as pd

# ============================================================
# 数据库连接配置（TiDB Cloud 云数据库）
# 如需切回本地 MySQL，注释掉本段、取消下一段注释
# ============================================================
DB_CONFIG = {
    "host": "gateway01.ap-southeast-1.prod.alicloud.tidbcloud.com",
    "port": 4000,
    "user": "rDFUT4kboJnMt4D.root",
    "password": "heN0NNouAueRvRQy",
    "database": "student_info",
    "charset": "utf8mb4",
    "ssl": {"ssl": True},
}

# ============================================================
# 本地 MySQL 连接配置（本地开发/调试时使用）
# ============================================================
# DB_CONFIG = {
#     "host": "localhost",
#     "user": "root",
#     "password": "122317",
#     "database": "student_info",
#     "charset": "utf8mb4",
# }

# ============================================================
# 账号与角色（简单登录 + 角色权限控制）
# 角色：admin=管理员（可增删改），guest=访客（只能查询/统计）
# ============================================================
USERS = {
    "admin": {"password": "admin123", "role": "管理员"},
    "guest": {"password": "guest123", "role": "访客"},
}

# 管理员可访问的功能（增删改），访客只能看这些之外的查询/统计
ADMIN_ONLY_MENU = ["➕ 录入学生", "✏️ 修改学生", "🗑️ 删除学生"]


# 页面基础配置
st.set_page_config(page_title="学生信息管理系统", page_icon="📚", layout="wide")


def get_conn():
    """获取数据库连接，操作后自动提交"""
    conn = pymysql.connect(**DB_CONFIG)
    return conn


# ============================================================
# 通用查询函数：返回 pandas DataFrame
# ============================================================
def query_df(sql, params=None):
    conn = get_conn()
    try:
        df = pd.read_sql(sql, conn, params=params)
        return df
    finally:
        conn.close()


def execute(sql, params=None):
    """执行增删改，自动 commit"""
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        st.error(f"操作失败：{e}")
        return False
    finally:
        conn.close()


# ============================================================
# 数据准备（学院/专业/班级下拉选项）
# ============================================================
@st.cache_data(ttl=60)
def load_options():
    colleges = query_df("SELECT college_id, college_name FROM college ORDER BY college_id")
    majors = query_df(
        "SELECT m.major_id, m.major_name, m.college_id, c.college_name "
        "FROM major m JOIN college c ON m.college_id=c.college_id ORDER BY m.major_id"
    )
    classes = query_df(
        "SELECT cl.class_id, cl.class_name, cl.grade, m.major_name "
        "FROM class cl JOIN major m ON cl.major_id=m.major_id ORDER BY cl.class_id"
    )
    return colleges, majors, classes


# ============================================================
# 登录逻辑
# ============================================================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "role" not in st.session_state:
    st.session_state.role = None

if not st.session_state.logged_in:
    st.title("🔐 学生信息管理系统 - 登录")
    with st.form("login_form"):
        col1, col2 = st.columns(2)
        username = col1.text_input("账号")
        password = col2.text_input("密码", type="password")
        submitted = st.form_submit_button("登录", type="primary")
    if submitted:
        user = USERS.get(username)
        if user and user["password"] == password:
            st.session_state.logged_in = True
            st.session_state.role = user["role"]
            st.success(f"登录成功！当前角色：{user['role']}")
            st.rerun()
        else:
            st.error("账号或密码错误！")
    st.caption("演示账号：admin / admin123（管理员） · guest / guest123（访客）")
    st.stop()

# ============================================================
# 侧边栏导航（登录后）
# ============================================================
st.sidebar.title("📚 学生信息管理系统")
st.sidebar.caption(f"👤 当前角色：{st.session_state.role}")
if st.sidebar.button("退出登录"):
    st.session_state.logged_in = False
    st.session_state.role = None
    st.rerun()

menu = st.sidebar.radio(
    "功能导航",
    ["🏠 首页概览", "➕ 录入学生", "🔍 查询学生", "✏️ 修改学生", "🗑️ 删除学生", "📊 统计展示"],
)

# 权限控制：访客尝试访问管理员功能时拦截
if st.session_state.role != "管理员" and menu in ADMIN_ONLY_MENU:
    st.warning(f"⚠️ 当前角色为【{st.session_state.role}】，无权限进行此操作。请使用管理员账号登录。")
    st.stop()

colleges, majors, classes = load_options()

# ============================================================
# 1. 首页概览
# ============================================================
if menu == "🏠 首页概览":
    st.title("学生信息管理系统")
    st.markdown("欢迎使用学生信息管理系统，请通过左侧导航选择功能。")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("学院数", int(query_df("SELECT COUNT(*) n FROM college")["n"][0]))
    c2.metric("专业数", int(query_df("SELECT COUNT(*) n FROM major")["n"][0]))
    c3.metric("班级数", int(query_df("SELECT COUNT(*) n FROM class")["n"][0]))
    c4.metric("学生数", int(query_df("SELECT COUNT(*) n FROM student")["n"][0]))

    st.subheader("学生总表")
    st.dataframe(
        query_df(
            "SELECT s.student_id 学号, s.name 姓名, s.gender 性别, s.birth_date 出生日期, "
            "s.phone 电话, cl.class_name 班级, m.major_name 专业, c.college_name 学院 "
            "FROM student s JOIN class cl ON s.class_id=cl.class_id "
            "JOIN major m ON cl.major_id=m.major_id "
            "JOIN college c ON m.college_id=c.college_id ORDER BY s.student_id"
        ),
        use_container_width=True,
    )

# ============================================================
# 2. 录入学生
# ============================================================
elif menu == "➕ 录入学生":
    st.title("录入学生信息")
    with st.form("insert_form"):
        col1, col2, col3 = st.columns(3)
        student_id = col1.text_input("学号 *", placeholder="如 2024001")
        name = col2.text_input("姓名 *", placeholder="如 张三")
        gender = col3.selectbox("性别 *", ["男", "女"])

        col4, col5, col6 = st.columns(3)
        birth_date = col4.date_input("出生日期")
        phone = col5.text_input("联系电话", placeholder="选填")

        # 级联选择：学院 -> 专业 -> 班级
        college_id = col6.selectbox("学院 *", colleges["college_id"], format_func=lambda x: colleges[colleges["college_id"] == x]["college_name"].iloc[0])

        major_opts = majors[majors["college_id"] == college_id]
        major_id = st.selectbox("专业 *", major_opts["major_id"], format_func=lambda x: major_opts[major_opts["major_id"] == x]["major_name"].iloc[0])

        class_opts = classes[classes["major_name"].isin([major_opts[major_opts["major_id"] == major_id]["major_name"].iloc[0]])]
        # 班级通过 专业名 关联
        class_id = st.selectbox(
            "班级 *",
            classes["class_id"],
            format_func=lambda x: f"{classes[classes['class_id']==x]['class_name'].iloc[0]}（{classes[classes['class_id']==x]['grade'].iloc[0]}级）",
        )

        submitted = st.form_submit_button("提交录入", type="primary")

    if submitted:
        if not student_id or not name:
            st.warning("学号和姓名为必填项！")
        else:
            ok = execute(
                "INSERT INTO student (student_id, name, gender, birth_date, phone, class_id) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (student_id, name, gender, birth_date, phone, int(class_id)),
            )
            if ok:
                st.success(f"学生 {name}（{student_id}）录入成功！")

# ============================================================
# 3. 查询学生（支持多条件联合筛选）
# ============================================================
elif menu == "🔍 查询学生":
    st.title("查询学生信息")
    col1, col2, col3, col4 = st.columns(4)
    kw_id = col1.text_input("学号（模糊）")
    kw_name = col2.text_input("姓名（模糊）")
    kw_gender = col3.selectbox("性别", ["全部", "男", "女"])
    kw_college = col4.selectbox("学院", ["全部"] + list(colleges["college_name"]))

    # 构建查询条件
    where, params = ["1=1"], []
    if kw_id:
        where.append("s.student_id LIKE %s")
        params.append(f"%{kw_id}%")
    if kw_name:
        where.append("s.name LIKE %s")
        params.append(f"%{kw_name}%")
    if kw_gender != "全部":
        where.append("s.gender = %s")
        params.append(kw_gender)
    if kw_college != "全部":
        where.append("c.college_name = %s")
        params.append(kw_college)

    sql = (
        "SELECT s.student_id 学号, s.name 姓名, s.gender 性别, s.birth_date 出生日期, "
        "s.phone 电话, cl.class_name 班级, m.major_name 专业, c.college_name 学院 "
        "FROM student s JOIN class cl ON s.class_id=cl.class_id "
        "JOIN major m ON cl.major_id=m.major_id "
        "JOIN college c ON m.college_id=c.college_id "
        "WHERE " + " AND ".join(where) + " ORDER BY s.student_id"
    )
    df = query_df(sql, params)
    st.caption(f"共查询到 {len(df)} 条记录")
    st.dataframe(df, use_container_width=True)

# ============================================================
# 4. 修改学生
# ============================================================
elif menu == "✏️ 修改学生":
    st.title("修改学生信息")
    all_students = query_df("SELECT student_id, name FROM student ORDER BY student_id")
    if all_students.empty:
        st.info("暂无学生数据")
    else:
        target = st.selectbox(
            "选择要修改的学生",
            all_students["student_id"],
            format_func=lambda x: f"{x} - {all_students[all_students['student_id']==x]['name'].iloc[0]}",
        )
        old = query_df("SELECT * FROM student WHERE student_id=%s", (target,)).iloc[0]

        with st.form("update_form"):
            col1, col2, col3 = st.columns(3)
            name = col1.text_input("姓名 *", value=old["name"])
            gender = col2.selectbox("性别 *", ["男", "女"], index=0 if old["gender"] == "男" else 1)
            birth_date = col3.date_input("出生日期", value=old["birth_date"])
            phone = col1.text_input("联系电话", value=old["phone"] if old["phone"] else "")
            class_id = col2.number_input("班级编号(class_id)", value=int(old["class_id"]), min_value=1)
            submitted = st.form_submit_button("保存修改", type="primary")

        if submitted:
            ok = execute(
                "UPDATE student SET name=%s, gender=%s, birth_date=%s, phone=%s, class_id=%s WHERE student_id=%s",
                (name, gender, birth_date, phone, int(class_id), target),
            )
            if ok:
                st.success(f"学生 {name} 信息已更新！")

# ============================================================
# 5. 删除学生
# ============================================================
elif menu == "🗑️ 删除学生":
    st.title("删除学生信息")
    all_students = query_df("SELECT student_id, name FROM student ORDER BY student_id")
    if all_students.empty:
        st.info("暂无学生数据")
    else:
        targets = st.multiselect(
            "选择要删除的学生（可多选）",
            all_students["student_id"],
            format_func=lambda x: f"{x} - {all_students[all_students['student_id']==x]['name'].iloc[0]}",
        )
        if targets:
            st.warning(f"⚠️ 即将删除 {len(targets)} 名学生，此操作不可撤销！")
            if st.button("确认删除", type="primary"):
                for t in targets:
                    execute("DELETE FROM student WHERE student_id=%s", (t,))
                st.success(f"已删除 {len(targets)} 名学生！")
                st.rerun()

# ============================================================
# 6. 统计展示（含图表可视化）
# ============================================================
elif menu == "📊 统计展示":
    st.title("统计展示")

    tab1, tab2, tab3 = st.tabs(["学院分布", "性别比例", "年级分布"])

    with tab1:
        st.subheader("各专业学生人数")
        major_cnt = query_df(
            "SELECT c.college_name 学院, m.major_name 专业, COUNT(s.student_id) 人数 "
            "FROM major m JOIN college c ON m.college_id=c.college_id "
            "LEFT JOIN class cl ON cl.major_id=m.major_id "
            "LEFT JOIN student s ON s.class_id=cl.class_id "
            "GROUP BY m.major_id ORDER BY 人数 DESC"
        )
        st.dataframe(major_cnt, use_container_width=True)
        st.bar_chart(major_cnt.set_index("专业")["人数"], use_container_width=True)

    with tab2:
        st.subheader("男女比例")
        gender_cnt = query_df("SELECT gender 性别, COUNT(*) 人数 FROM student GROUP BY gender")
        st.dataframe(gender_cnt, use_container_width=True)
        st.bar_chart(gender_cnt.set_index("性别")["人数"], use_container_width=True)

    with tab3:
        st.subheader("各年级学生人数")
        grade_cnt = query_df(
            "SELECT cl.grade 年级, COUNT(s.student_id) 人数 "
            "FROM class cl LEFT JOIN student s ON s.class_id=cl.class_id "
            "GROUP BY cl.grade ORDER BY cl.grade"
        )
        st.dataframe(grade_cnt, use_container_width=True)
        st.bar_chart(grade_cnt.set_index("年级")["人数"], use_container_width=True)

    # 数据导出（加分项）
    st.divider()
    st.subheader("导出数据")
    full = query_df(
        "SELECT s.student_id 学号, s.name 姓名, s.gender 性别, s.birth_date 出生日期, "
        "s.phone 电话, cl.class_name 班级, m.major_name 专业, c.college_name 学院 "
        "FROM student s JOIN class cl ON s.class_id=cl.class_id "
        "JOIN major m ON cl.major_id=m.major_id "
        "JOIN college c ON m.college_id=c.college_id ORDER BY s.student_id"
    )
    st.download_button(
        "⬇️ 导出学生数据为 CSV",
        full.to_csv(index=False).encode("utf-8-sig"),
        file_name="学生信息.csv",
        mime="text/csv",
    )
