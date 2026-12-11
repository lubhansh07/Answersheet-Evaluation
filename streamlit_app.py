"""
streamlit_app.py
----------------
Streamlit Cloud entrypoint for UniEval — Multi-University Automated Descriptive
Answer Sheet Evaluation Portal. Reuses all backend ML, CV, OCR, PDF, and DB modules.
"""

import base64
import json
import os
import sys
import tempfile

# Keep memory within Streamlit Cloud free tier by using Tesseract + PyMuPDF unless overridden
os.environ.setdefault("UNIEVAL_DISABLE_EASYOCR", "1")
os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 4))

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import streamlit as st

st.set_page_config(
    page_title="UniEval — Multi-University Answer Sheet Evaluation",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource(show_spinner="Initializing NLP corpora, ML ensemble & database...")
def bootstrap_engine():
    missing = []
    for mod in ("nltk", "sklearn", "cv2", "pytesseract", "reportlab", "fitz", "mongomock"):
        try:
            __import__(mod)
        except ImportError:
            missing.append(mod)
    if missing:
        return {"missing": missing}

    import nltk

    for pkg in ("punkt", "punkt_tab", "stopwords", "wordnet", "omw-1.4"):
        try:
            nltk.download(pkg, quiet=True)
        except Exception:
            pass

    from modules.db import init_db
    from modules.evaluator import is_ml_model_ready, get_ml_model_name
    from modules.ocr import get_ocr_status

    init_db()
    return {
        "missing": [],
        "ml_ready": is_ml_model_ready(),
        "ml_name": get_ml_model_name(),
        "ocr": get_ocr_status(),
    }


engine_info = bootstrap_engine()
if engine_info.get("missing"):
    st.error(
        "Missing Python packages on Streamlit Cloud: `"
        + ", ".join(engine_info["missing"])
        + "`. Make sure `requirements.txt` and `packages.txt` are in the root of your GitHub repository, "
        + "then click **Manage app (bottom right) -> ⋮ -> Reboot app**."
    )
    st.stop()

from modules.evaluator import evaluate, batch_evaluate
from modules.ocr import (
    extract_text_from_file,
    extract_booklet_page_previews,
    extract_booklet_cover_metadata,
    align_and_match_booklets,
    filter_booklet_answer_body,
)
from modules.report_generator import generate_pdf_report_bytes, generate_csv_gradebook_text
from modules.db import (
    authenticate_user,
    register_user,
    save_evaluation,
    get_all_evaluations,
    get_student_multi_subject_report,
    delete_evaluation,
    get_dashboard_summary_stats,
    create_review_request,
    get_student_review_requests,
    get_all_review_requests,
    resolve_review_request,
)

PARTNER_UNIVERSITIES = [
    ("VTU", "Visvesvaraya Technological University (VTU)"),
    ("NMIT", "Nitte Meenakshi Institute of Technology"),
    ("AU", "Anna University, Chennai"),
    ("MU", "University of Mumbai"),
    ("DU", "University of Delhi"),
    ("AKTU", "Dr. A.P.J. Abdul Kalam Technical University"),
    ("SRMIST", "SRM Institute of Science & Technology"),
]


def load_bda_answerkey():
    nf_path = os.path.join(BACKEND_DIR, "training", "new_folder_dataset.json")
    if os.path.exists(nf_path):
        with open(nf_path, "r", encoding="utf-8") as f:
            nf = json.load(f)
        lines = [
            "BIG DATA ANALYTICS (17CS61) — MSE-1 OFFICIAL ANSWER KEY",
            "Total Marks: 30 (Variable Marks Per Sub-Question)",
            "",
        ]
        for q in nf.get("questions", []):
            lines.append(f"{q['question_id']} {q['question']} [{int(q['max_marks'])} Marks]")
            lines.append(q["model_answer"])
            lines.append("")
        return "\n".join(lines).strip()
    return ""


def render_question_result_card(idx: int, r: dict):
    qid = r.get("question_id") or r.get("question") or f"Q{idx+1}"
    marks = r.get("obtained_marks", 0)
    max_m = r.get("max_marks", 10)
    pct = r.get("percentage", 0.0)
    grade = r.get("grade", "D")
    brief = r.get("answer_brief") or {}
    kw = r.get("keywords") or {}
    bd = r.get("breakdown") or {}

    with st.container(border=True):
        c1, c2, c3 = st.columns([4, 1.3, 1])
        c1.markdown(f"**{qid}**")
        c2.metric("Marks", f"{marks} / {max_m}")
        c3.metric("Grade", f"{grade} ({pct:.1f}%)")

        if brief:
            st.caption(brief.get("summary") or r.get("feedback", ""))
            if brief.get("covered_points"):
                st.markdown(f"**Covered:** {', '.join(brief['covered_points'])}")
            if brief.get("missing_points"):
                st.markdown(f"**Missing / Gaps:** {', '.join(brief['missing_points'])}")
            if brief.get("marks_rationale"):
                st.info(brief["marks_rationale"])

        m_col1, m_col2, m_col3 = st.columns(3)
        m_col1.progress(min(max(float(bd.get("cosine_similarity", 0)) / 100.0, 0.0), 1.0), text=f"Semantic: {bd.get('cosine_similarity', 0)}%")
        m_col2.progress(min(max(float(bd.get("keyword_coverage", 0)) / 100.0, 0.0), 1.0), text=f"Keywords: {bd.get('keyword_coverage', 0)}%")
        m_col3.progress(min(max(float(bd.get("length_adequacy", 0)) / 100.0, 0.0), 1.0), text=f"Length: {bd.get('length_adequacy', 0)}%")

        if kw.get("matched") or kw.get("missing"):
            st.caption(
                f"Matched: {', '.join(kw.get('matched', [])[:10]) or 'None'} | "
                f"Missing: {', '.join(kw.get('missing', [])[:10]) or 'None'}"
            )

        # Collapsed by default: only shown when clicked!
        stud_wc = len(str(r.get("student_answer", "") or "").split())
        with st.expander(f"View Model Key & Student Written Answer ({stud_wc} words)", expanded=False):
            col_m, col_s = st.columns(2)
            with col_m:
                st.markdown("**Model Answer Key**")
                st.text_area("Model Key", value=r.get("model_answer", ""), height=220, disabled=True, key=f"m_{idx}_{id(r)}", label_visibility="collapsed")
            with col_s:
                st.markdown("**Complete Student Written Answer**")
                st.text_area("Student Answer", value=r.get("student_answer", "") or "(No written response)", height=220, disabled=True, key=f"s_{idx}_{id(r)}", label_visibility="collapsed")


def render_login_gateway():
    st.markdown("## 🎓 UniEval — Multi-University Answer Sheet Evaluation Portal")
    st.caption("Automated descriptive script grading with CV preprocessing, OCR, 26-D ML Voting Ensemble, and institutional reporting.")

    col_left, col_right = st.columns([1.15, 1])
    with col_left:
        st.markdown(
            """
            ### Portal Capabilities
            - **Typed & Handwritten Evaluation:** Evaluate typed answers, scanned multi-page booklets (`1A–3C`), and bulk class PDFs.
            - **Per-Question Diagnostic Briefs:** Variable max-mark support with covered concepts, gaps, and marks rationale.
            - **On-Demand Answer Comparison & Scanned Viewer:** Inspect upright scanned pages and expand student vs. key text on click.
            - **University-Branded Exports & Appeals:** Download PDF scorecards, CSV gradebooks, and resolve student re-evaluation requests.
            """
        )
        ocr_status = engine_info.get("ocr", {})
        st.info(
            f"**Engine Status:** ML Ready = `{engine_info.get('ml_ready')}` | "
            f"Primary OCR = `{ocr_status.get('primary_engine', 'Tesseract')}`"
        )

    with col_right:
        with st.container(border=True):
            univ_labels = [name for _, name in PARTNER_UNIVERSITIES] + ["Other University / Custom Institution..."]
            chosen = st.selectbox("University / Autonomous Institution *", univ_labels)
            if chosen.startswith("Other University"):
                custom_u = st.text_input("Enter University / Institution Name", placeholder="e.g. Bangalore University")
                univ_name = custom_u.strip() or "University Examination Portal"
                univ_code = "".join(w[0] for w in univ_name.split()[:5]).upper() or "UNIV"
            else:
                univ_name = chosen
                univ_code = next(code for code, nm in PARTNER_UNIVERSITIES if nm == chosen)

            tab_stu, tab_fac, tab_reg = st.tabs(["Student Login", "Faculty Login", "Create Account"])

            with tab_stu:
                s_id = st.text_input("Student Roll Number or Username", placeholder="e.g. CS101", key="stu_id")
                s_pw = st.text_input("Password", type="password", key="stu_pw")
                if st.button("Sign in to Student Portal", type="primary", use_container_width=True):
                    user = authenticate_user(s_id, s_pw)
                    if user and user.get("role") == "student":
                        user["university_name"] = univ_name
                        user["university_code"] = univ_code
                        st.session_state["user"] = user
                        st.rerun()
                    else:
                        st.error("Invalid student credentials.")
                if st.button("Quick Student Demo Login (Aryan Sharma · CS101)", use_container_width=True):
                    user = authenticate_user("CS101", "student123")
                    if user:
                        user["university_name"] = univ_name
                        user["university_code"] = univ_code
                        st.session_state["user"] = user
                        st.rerun()

            with tab_fac:
                t_id = st.text_input("Teacher Username or Email", placeholder="e.g. teacher", key="fac_id")
                t_pw = st.text_input("Password", type="password", key="fac_pw")
                if st.button("Sign in to Faculty Workspace", type="primary", use_container_width=True):
                    user = authenticate_user(t_id, t_pw)
                    if user and user.get("role") == "teacher":
                        user["university_name"] = univ_name
                        user["university_code"] = univ_code
                        st.session_state["user"] = user
                        st.rerun()
                    else:
                        st.error("Invalid faculty credentials.")
                if st.button("Quick Faculty Demo Login (Dr. Alok Verma · teacher)", use_container_width=True):
                    user = authenticate_user("teacher", "admin123")
                    if user:
                        user["university_name"] = univ_name
                        user["university_code"] = univ_code
                        st.session_state["user"] = user
                        st.rerun()

            with tab_reg:
                r_role = st.selectbox("Role", ["student", "teacher"])
                r_name = st.text_input("Full Name")
                r_user = st.text_input("Username")
                r_roll = st.text_input("Student Roll Number (if student)")
                r_dept = st.text_input("Department", value="Computer Science & Engineering")
                r_email = st.text_input("Email")
                r_pw = st.text_input("Create Password", type="password", key="reg_pw")
                if st.button("Create Account", type="primary", use_container_width=True):
                    ok, msg, new_user = register_user(r_user, r_pw, r_name, r_role, r_roll or None, r_email, r_dept)
                    if ok and new_user:
                        new_user["university_name"] = univ_name
                        new_user["university_code"] = univ_code
                        st.session_state["user"] = new_user
                        st.rerun()
                    else:
                        st.error(msg)


def render_teacher_portal(user: dict):
    univ_name = st.session_state.get("univ_name", user.get("university_name", PARTNER_UNIVERSITIES[0][1]))
    st.markdown(f"### 👨‍🏫 Faculty Workspace — {univ_name}")

    page = st.sidebar.radio(
        "Navigation",
        ["Answer Sheet Evaluation", "Class Gradebook", "Student Appeals Queue"],
    )

    if page == "Answer Sheet Evaluation":
        eval_mode = st.radio(
            "Evaluation Mode",
            ["Typed Answer Sheet", "Handwritten Booklet (1A–3C)", "Entire Class (Bulk Upload)"],
            horizontal=True,
        )

        if eval_mode == "Typed Answer Sheet":
            c1, c2 = st.columns(2)
            s_name = c1.text_input("Student Name", value="Student")
            exam = c2.text_input("Subject / Exam Title", value="Descriptive Assessment")
            q_txt = st.text_input("Question", value="Explain the 5 Vs of Big Data.")
            m_ans = st.text_area("Model Answer Key", height=130)
            s_ans = st.text_area("Student Written Answer", height=130)
            max_m = st.number_input("Maximum Marks", min_value=1.0, max_value=100.0, value=10.0, step=0.5)
            if st.button("Evaluate Typed Answer", type="primary"):
                if not m_ans.strip() or not s_ans.strip():
                    st.warning("Please provide both Model Answer Key and Student Answer.")
                else:
                    res = evaluate(m_ans, s_ans, max_marks=float(max_m), question=q_txt)
                    st.session_state["last_typed_eval"] = (s_name, exam, res)

            if "last_typed_eval" in st.session_state:
                s_name, exam, res = st.session_state["last_typed_eval"]
                render_question_result_card(0, res)
                pdf_buf = generate_pdf_report_bytes(
                    s_name, exam, [res],
                    {
                        "total_obtained": res["obtained_marks"],
                        "total_max": res["max_marks"],
                        "overall_percentage": res["percentage"],
                        "overall_grade": res["grade"],
                        "overall_category": res["category"],
                        "overall_feedback": res["feedback"],
                    },
                    university_name=univ_name,
                )
                st.download_button("Download PDF Scorecard", data=pdf_buf.getvalue(), file_name=f"{s_name}_Scorecard.pdf", mime="application/pdf")

        elif eval_mode == "Handwritten Booklet (1A–3C)":
            c1, c2, c3 = st.columns(3)
            b_name = c1.text_input("Student Name (optional, auto-read from cover)")
            b_roll = c2.text_input("Roll / USN (optional)")
            b_exam = c3.text_input("Subject / Exam Title", value="Big Data Analytics (17CS61)")

            if st.button("Load Bundled Big Data Analytics (17CS61) Answer Key"):
                st.session_state["booklet_model_txt"] = load_bda_answerkey()
                st.session_state["booklet_custom_marks"] = "1A:8, 1B:7, 2A:7, 2B:3, 2C:5, 3A:6, 3B:6, 3C:3"

            model_file = st.file_uploader("Upload Model Answer Key (PDF/DOCX/TXT) or paste below", type=["pdf", "docx", "txt"])
            model_txt = st.text_area("Model Answer Key Text", key="booklet_model_txt", height=160)
            custom_marks = st.text_input("Custom Marks per Sub-Question", key="booklet_custom_marks", value="1A:8, 1B:7, 2A:7, 2B:3, 2C:5, 3A:6, 3B:6, 3C:3")
            default_max = st.number_input("Default Max Marks (if unspecified)", min_value=1.0, max_value=100.0, value=7.0)
            student_file = st.file_uploader("Upload Student Scanned Answer Booklet (PDF/Image)", type=["pdf", "png", "jpg", "jpeg"])

            if st.button("Evaluate Complete Answer Booklet", type="primary"):
                if not student_file:
                    st.warning("Please upload a student answer booklet PDF or image.")
                else:
                    with st.spinner("Restoring scan pages, running OCR & scoring 26-D ML ensemble..."):
                        with tempfile.TemporaryDirectory() as tmpdir:
                            m_txt_resolved = model_txt.strip()
                            if model_file is not None and not m_txt_resolved:
                                mp = os.path.join(tmpdir, model_file.name)
                                open(mp, "wb").write(model_file.getvalue())
                                m_txt_resolved = extract_text_from_file(mp).get("text", "")
                            if not m_txt_resolved:
                                st.error("Please upload or paste a Model Answer Key.")
                            else:
                                sp = os.path.join(tmpdir, student_file.name)
                                open(sp, "wb").write(student_file.getvalue())
                                s_ocr = extract_text_from_file(sp, include_previews=True, max_previews=8)
                                s_text = s_ocr.get("text", "")
                                cover = extract_booklet_cover_metadata(s_text)
                                resolved_name = b_name.strip() or cover.get("student_name") or os.path.splitext(student_file.name)[0]
                                resolved_roll = b_roll.strip() or cover.get("roll_no") or "STD_001"
                                aligned = align_and_match_booklets(m_txt_resolved, s_text, default_max_marks=float(default_max), custom_marks_map=custom_marks.strip() or None)
                                eval_res = batch_evaluate(aligned, max_marks_per_question=float(default_max))
                                st.session_state["last_booklet"] = {
                                    "student_name": resolved_name,
                                    "student_id": resolved_roll,
                                    "exam_title": b_exam,
                                    "results": eval_res["results"],
                                    "summary": eval_res["summary"],
                                    "page_images": s_ocr.get("page_images") or extract_booklet_page_previews(sp, max_pages=8),
                                    "full_text": filter_booklet_answer_body(s_text),
                                }

            if "last_booklet" in st.session_state:
                bk = st.session_state["last_booklet"]
                sm = bk["summary"]
                k1, k2, k3, k4 = st.columns(4)
                k1.metric("Student", f"{bk['student_name']} ({bk['student_id']})")
                k2.metric("Total Score", f"{sm['total_obtained']} / {sm['total_max']}")
                k3.metric("Percentage", f"{sm['overall_percentage']}%")
                k4.metric("Grade", sm["overall_grade"])

                if bk.get("page_images"):
                    with st.expander(f"Original Scanned Answer Booklet Pages ({len(bk['page_images'])} pages)", expanded=False):
                        cols = st.columns(4)
                        for idx, p_obj in enumerate(bk["page_images"]):
                            img_b64 = p_obj["image"].split(",", 1)[-1]
                            cols[idx % 4].image(base64.b64decode(img_b64), caption=f"Page {p_obj['page']}", use_container_width=True)

                if bk.get("full_text"):
                    with st.expander("Complete Transcribed Answer Script (click to view)", expanded=False):
                        st.text(bk["full_text"])

                for idx, r in enumerate(bk["results"]):
                    render_question_result_card(idx, r)

                c_save, c_pdf = st.columns(2)
                if c_save.button("Save Booklet to Class Gradebook", use_container_width=True):
                    save_evaluation(
                        student_name=bk["student_name"],
                        student_id=bk["student_id"],
                        subject_name=bk["exam_title"],
                        exam_title=bk["exam_title"],
                        total_obtained=sm["total_obtained"],
                        total_max=sm["total_max"],
                        percentage=sm["overall_percentage"],
                        grade=sm["overall_grade"],
                        category=sm["overall_category"],
                        feedback=sm["overall_feedback"],
                        scoring_method=sm.get("scoring_method", "ML Ensemble"),
                        detailed_results=bk["results"],
                        summary=sm,
                    )
                    st.success("Saved to Gradebook.")
                pdf_buf = generate_pdf_report_bytes(bk["student_name"], bk["exam_title"], bk["results"], sm, university_name=univ_name)
                c_pdf.download_button("Download Official PDF Scorecard", data=pdf_buf.getvalue(), file_name=f"{bk['student_id']}_Scorecard.pdf", mime="application/pdf", use_container_width=True)

        else:
            st.info("Upload one Answer Key and multiple student PDFs to grade an entire class in parallel.")
            c_subj = st.text_input("Subject / Course Name", value="Big Data Analytics (17CS61)")
            if st.button("Load BDA Answer Key", key="cls_load_bda"):
                st.session_state["cls_model_txt"] = load_bda_answerkey()
            c_model = st.text_area("Class Model Answer Key", key="cls_model_txt", height=140)
            c_marks = st.text_input("Custom Marks Map", value="1A:8, 1B:7, 2A:7, 2B:3, 2C:5, 3A:6, 3B:6, 3C:3")
            c_files = st.file_uploader("Upload Student Booklets (Multiple PDFs)", type=["pdf"], accept_multiple_files=True)
            if st.button("Evaluate Entire Class", type="primary") and c_files and c_model.strip():
                rows = []
                prog = st.progress(0.0)
                with tempfile.TemporaryDirectory() as tmpdir:
                    for i, sf in enumerate(c_files):
                        sp = os.path.join(tmpdir, sf.name)
                        open(sp, "wb").write(sf.getvalue())
                        s_ocr = extract_text_from_file(sp, include_previews=False)
                        s_text = s_ocr.get("text", "")
                        cover = extract_booklet_cover_metadata(s_text)
                        sname = cover.get("student_name") or os.path.splitext(sf.name)[0]
                        sroll = cover.get("roll_no") or f"STD_{i+1:03d}"
                        aligned = align_and_match_booklets(c_model, s_text, default_max_marks=7.0, custom_marks_map=c_marks)
                        ev = batch_evaluate(aligned, max_marks_per_question=7.0)
                        sm = ev["summary"]
                        rows.append({
                            "student_name": sname,
                            "student_id": sroll,
                            "total_obtained": sm["total_obtained"],
                            "total_max": sm["total_max"],
                            "percentage": sm["overall_percentage"],
                            "grade": sm["overall_grade"],
                            "category": sm["overall_category"],
                            "results": ev["results"],
                            "summary": sm,
                        })
                        prog.progress((i + 1) / len(c_files))
                st.session_state["last_class_rows"] = (c_subj, rows)

            if "last_class_rows" in st.session_state:
                subj, rows = st.session_state["last_class_rows"]
                st.dataframe([
                    {"Roll / USN": r["student_id"], "Student": r["student_name"], "Marks": f"{r['total_obtained']} / {r['total_max']}", "%": r["percentage"], "Grade": r["grade"]}
                    for r in rows
                ], use_container_width=True)
                csv_txt = generate_csv_gradebook_text(rows)
                st.download_button("Export Class Gradebook CSV", data=csv_txt, file_name="Class_Gradebook.csv", mime="text/csv")

    elif page == "Class Gradebook":
        stats = get_dashboard_summary_stats()
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Evaluations", stats.get("total_evaluations", 0))
        k2.metric("Students", stats.get("total_students", 0))
        k3.metric("Subjects", stats.get("total_subjects", 0))
        k4.metric("Class Avg %", f"{stats.get('overall_average_percentage', 0)}%")
        records = get_all_evaluations()
        st.dataframe([
            {"ID": r.get("id"), "Student": r.get("student_name"), "Roll": r.get("student_id"), "Subject": r.get("subject_name"), "Marks": f"{r.get('total_obtained')} / {r.get('total_max')}", "%": r.get("percentage"), "Grade": r.get("grade")}
            for r in records
        ], use_container_width=True)
        if records:
            sel_id = st.selectbox("Inspect Saved Evaluation", [f"{r['id']} — {r.get('student_name')} ({r.get('subject_name')})" for r in records])
            rec_id = str(sel_id).split(" — ")[0]
            rec = next((r for r in records if str(r.get("id")) == rec_id), None)
            if rec:
                for idx, q in enumerate(rec.get("detailed_results", [])):
                    render_question_result_card(idx, q)
                if st.button("Delete Selected Record"):
                    delete_evaluation(rec["id"])
                    st.rerun()

    else:
        st.subheader("Student Re-Evaluation Appeals")
        reviews = get_all_review_requests()
        if not reviews:
            st.info("No re-evaluation requests submitted yet.")
        for rv in reviews:
            with st.container(border=True):
                st.markdown(f"**#{rv.get('numeric_id')} — {rv.get('student_name')} ({rv.get('student_id')}) | {rv.get('subject_name')} ({rv.get('question_no')})**")
                st.write(f"**Status:** `{rv.get('status')}` | **Current Marks:** {rv.get('current_marks')} / {rv.get('max_marks')}")
                st.write(f"**Student Remarks:** {rv.get('student_remarks')}")
                if rv.get("status") != "Resolved":
                    new_m = st.number_input("Updated Marks", value=float(rv.get("current_marks", 0)), key=f"rv_m_{rv['numeric_id']}")
                    f_rem = st.text_input("Faculty Remarks", key=f"rv_r_{rv['numeric_id']}")
                    if st.button("Resolve Appeal", key=f"rv_btn_{rv['numeric_id']}"):
                        resolve_review_request(rv["numeric_id"], "Resolved", new_m, f_rem, user.get("full_name", "Faculty"))
                        st.success("Appeal resolved.")
                        st.rerun()
                else:
                    st.success(f"Resolved by {rv.get('resolved_by')}: {rv.get('teacher_remarks')} (Updated: {rv.get('updated_marks')})")


def render_student_portal(user: dict):
    univ_name = st.session_state.get("univ_name", user.get("university_name", PARTNER_UNIVERSITIES[0][1]))
    sid = user.get("student_id") or user.get("username") or "CS101"
    st.markdown(f"### 🎓 Student Results Portal — {user.get('full_name')} ({sid}) · {univ_name}")

    report = get_student_multi_subject_report(sid)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Evaluated Subjects", report.get("total_subjects_count", 0))
    k2.metric("Overall Average", f"{report.get('overall_average_pct', 0)}%")
    k3.metric("Overall Grade", report.get("overall_grade", "—"))
    k4.metric("Top Subject", report.get("top_subject", "N/A"))

    records = report.get("records", [])
    for rec in records:
        with st.expander(f"{rec.get('subject_name')} — {rec.get('total_obtained')} / {rec.get('total_max')} ({rec.get('percentage')}%, Grade {rec.get('grade')})", expanded=False):
            for idx, q in enumerate(rec.get("detailed_results", [])):
                render_question_result_card(idx, q)
            pdf_buf = generate_pdf_report_bytes(
                user.get("full_name", sid),
                rec.get("subject_name", "Exam"),
                rec.get("detailed_results", []),
                rec.get("summary") or {"total_obtained": rec.get("total_obtained"), "total_max": rec.get("total_max"), "overall_percentage": rec.get("percentage"), "overall_grade": rec.get("grade")},
                university_name=univ_name,
            )
            st.download_button("Download Subject PDF Report", data=pdf_buf.getvalue(), file_name=f"{sid}_{rec.get('subject_name','Report')}.pdf", mime="application/pdf", key=f"dl_{rec.get('id')}")

    st.divider()
    st.subheader("Submit Re-Evaluation Request")
    if records:
        subj = st.selectbox("Select Subject", [r.get("subject_name") for r in records])
        q_no = st.text_input("Question Number", value="Q1")
        reason = st.text_area("Reason for Re-Evaluation")
        if st.button("Submit Appeal", type="primary"):
            rec = next((r for r in records if r.get("subject_name") == subj), records[0])
            create_review_request(sid, user.get("full_name", sid), subj, rec.get("id"), q_no, rec.get("total_obtained", 0), rec.get("total_max", 100), reason)
            st.success("Review request submitted to faculty.")
            st.rerun()

    st.subheader("My Submitted Appeals")
    for rv in get_student_review_requests(sid):
        st.info(f"**{rv.get('subject_name')} ({rv.get('question_no')})** — Status: `{rv.get('status')}` | Remarks: {rv.get('student_remarks')}")


def main():
    user = st.session_state.get("user")
    if not user:
        render_login_gateway()
        return

    with st.sidebar:
        st.markdown("## 🎓 UniEval")
        univ_names = [nm for _, nm in PARTNER_UNIVERSITIES]
        cur_u = user.get("university_name", univ_names[0])
        if cur_u not in univ_names:
            univ_names = [cur_u] + univ_names
        st.session_state["univ_name"] = st.selectbox("Active University", univ_names, index=univ_names.index(cur_u))
        st.caption(f"Signed in as **{user.get('full_name')}** (`{user.get('role')}`)")
        if st.button("Sign out", use_container_width=True):
            st.session_state.clear()
            st.rerun()

    if user.get("role") == "teacher":
        render_teacher_portal(user)
    else:
        render_student_portal(user)


if __name__ == "__main__":
    main()
