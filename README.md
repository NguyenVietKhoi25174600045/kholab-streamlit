# KhoLab — Mô phỏng nhu cầu và tối ưu tồn kho
Ứng dụng Streamlit cho đề tài Mô phỏng ngẫu nhiên ứng dụng. Dữ liệu là dữ liệu mô phỏng tổng hợp, không phải giao dịch thực tế. Không có tài khoản đăng nhập hoặc cơ sở dữ liệu người dùng trong app.

## Chạy trên Windows (VS Code)
Mở Terminal tại thư mục chứa app.py, dùng Python 3.12 hoặc 3.13:
```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
Mở địa chỉ do Streamlit in ra (mặc định http://localhost:8501).

## Triển khai Streamlit Community Cloud (công khai)
1. Tạo repository GitHub mới ở https://github.com/new, tên gợi ý `kholab-streamlit`, chọn **Public**.
2. Giải nén ZIP. Tải **các tệp và thư mục bên trong KhoLab_Streamlit** lên root repo; cần có app.py, model.py, requirements.txt, sim_report.py, data/ và .streamlit/. Không tải nguyên ZIP.
3. Đăng nhập https://share.streamlit.io bằng tài khoản có kết nối GitHub. Người triển khai phải đăng nhập; người xem app public không cần đăng nhập.
4. Chọn Create app / New app, chọn app từ GitHub, nhập repository vừa tạo, branch main, main file path app.py. Advanced settings: Python 3.12. Custom subdomain gợi ý kholab-simulation (nếu còn trống). Chọn Deploy.
5. Kiểm tra app settings > Sharing, chọn Public nếu chưa public. Sao chép URL .streamlit.app thực tế do Streamlit cấp. Kiểm tra bằng cửa sổ ẩn danh.
Tài liệu: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy và https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app

## File
- app.py: giao diện Streamlit 7 trang.
- model.py: động cơ mô phỏng tham số tùy chỉnh, dùng NumPy.
- sim_report.py: mã nguồn báo cáo đã rà soát; chạy riêng để sinh kết quả báo cáo.
- data/: kết quả được kiểm chứng và hình ảnh báo cáo.
- requirements.txt: thư viện.
- .streamlit/config.toml: theme.

## Kiểm thử
Bộ mặc định dùng cùng thứ tự sinh số ngẫu nhiên NumPy 2.3.5 như bản báo cáo. Đã kiểm tra 3 cấu hình cơ sở + 42 tổ hợp Grid Search, 11 chỉ tiêu khớp dữ liệu gốc. Tất cả 7 trang ứng dụng đã kiểm thử bằng Streamlit AppTest, bao gồm gửi form mô phỏng 1000 lần. Các kết quả thử nghiệm riêng không ghi đè kết quả gốc.
