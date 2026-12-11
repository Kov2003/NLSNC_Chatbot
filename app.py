"""Thành viên 4 triển khai giao diện Streamlit và tích hợp các module."""


import streamlit as st


def main() -> None:
    """Hiển thị màn hình khởi động của bộ khung MVP."""
    st.set_page_config(page_title="Chatbot luật giao thông")
    st.title("Chatbot tra cứu luật giao thông")
    st.info("Các chức năng hỏi đáp đang chờ triển khai. Xem phân công trong CONTRIBUTING.md.")


if __name__ == "__main__":
    main()
