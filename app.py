"""Streamlit app entry for the v0.1 video summary agent."""

from pathlib import Path

import streamlit as st

from config import SUMMARY_TYPES
from main import run_video_summary
from tools.text_tool import read_text
from tools.video_tool import save_uploaded_video


def render_app() -> None:
    """Render the v0.1 single-page video summary workflow."""
    st.title("视频内容总结 Agent")
    st.write("上传本地 mp4 视频后，系统将生成结构化 Markdown 总结。")

    uploaded_video = st.file_uploader("上传 mp4 视频", type=["mp4"])
    summary_type = st.selectbox("总结类型", SUMMARY_TYPES)

    status_area = st.empty()
    progress_area = st.empty()
    result_area = st.container()

    if st.button("开始总结"):
        if uploaded_video is None:
            status_area.warning("未检测到视频文件，请重新上传。")
            return

        progress_bar = progress_area.progress(0, text="等待开始")

        def update_progress(percent: int, message: str) -> None:
            progress_bar.progress(percent, text=message)
            status_area.info(message)

        try:
            update_progress(3, "保存上传视频")
            with st.spinner("正在保存视频..."):
                video_path = save_uploaded_video(uploaded_video)

            with st.spinner("正在处理视频..."):
                result = run_video_summary(Path(video_path), summary_type, progress_callback=update_progress)

            if result.get("status") != "success":
                status_area.error(result.get("error_message") or "处理失败，请重新尝试。")
                return

            summary_path = Path(result["summary_path"])
            summary_markdown = read_text(summary_path)
            status_area.success("处理完成。")
            progress_bar.progress(100, text="处理完成")

            with result_area:
                st.subheader("总结结果")
                st.markdown(summary_markdown)
                st.download_button(
                    label="下载 Markdown",
                    data=summary_markdown,
                    file_name="summary.md",
                    mime="text/markdown",
                )

        except Exception as exc:
            status_area.error(str(exc))


if __name__ == "__main__":
    render_app()
