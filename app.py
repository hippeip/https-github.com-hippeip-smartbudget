import streamlit as st
import pandas as pd
import random
from datetime import datetime, timedelta
import plotly.express as px

st.set_page_config(page_title="Open Banking Personal Finance", layout="wide")

st.title("Smart Budget - Ứng dụng Open Banking Quản lý chi tiêu cá nhân")
st.write("Kết nối nhiều tài khoản ngân hàng và phân tích thu chi tổng hợp theo thời gian.")

# --- Sidebar điều hướng ---
page = st.sidebar.radio("Chọn mục hiển thị", ["Tổng quan tài khoản", "Biến động thu chi"])

# --- Danh sách ngân hàng ---
banks = ["Vietcombank", "BIDV", "Techcombank", "MB Bank", "VPBank"]
selected_banks = st.sidebar.multiselect("Chọn ngân hàng muốn kết nối:", banks, default=["Vietcombank", "BIDV"])

# --- Ngưỡng chi tiêu ---
spending_threshold = st.sidebar.number_input("Đặt ngưỡng chi tiêu (VNĐ):", 
                                             min_value=0, 
                                             value=20_000_000, 
                                             step=1_000_000,
                                             help="Đặt ngưỡng chi tiêu cho kỳ (Tuần/Tháng/Năm) bạn đang xem.")

# --- Dùng st.session_state để giữ dữ liệu ổn định ---
# Kiểm tra nếu 'app_data' chưa có, HOẶC nếu danh sách ngân hàng đã thay đổi
if 'app_data' not in st.session_state or st.session_state.get('current_banks') != set(selected_banks):
    
    # Cập nhật danh sách ngân hàng hiện tại trong session
    st.session_state.current_banks = set(selected_banks)
    
    # 1. Tạo dữ liệu giao dịch (Transactions)
    categories_income = ["Lương", "Thưởng"] # Đã bỏ "Lãi tiết kiệm"
    categories_spend = ["Ăn uống", "Giải trí", "Mua sắm", "Đi lại", "Hóa đơn"]
    all_transactions = []
    
    for bank in selected_banks:
        for i in range(120):  # 120 giao dịch trong 6 tháng
            date = datetime.now() - timedelta(days=random.randint(0, 180), 
                                              hours=random.randint(0, 23), 
                                              minutes=random.randint(0, 59))
            if random.random() < 0.3:
                category = random.choice(categories_income)
                # Sửa logic để Lương > Thưởng
                if category == "Lương":
                    amount = random.randint(10_000_000, 30_000_000) # Lương (cao)
                else: # "Thưởng"
                    amount = random.randint(1_000_000, 10_000_000) # Thưởng (thấp hơn)
            else:
                category = random.choice(categories_spend)
                amount = -random.randint(50_000, 3_000_000)
            all_transactions.append([bank, date, category, amount])

    if all_transactions:
        df = pd.DataFrame(all_transactions, columns=["Ngân hàng", "Thời gian", "Danh mục", "Số tiền"])
        df["Thời gian"] = pd.to_datetime(df["Thời gian"])
        
        # --- Tối ưu hóa tốc độ trích xuất ---
        # Sử dụng .dt accessor một lần để tăng hiệu suất
        dt_accessor = df["Thời gian"].dt
        df["Ngày"] = dt_accessor.floor('D') # Nhanh hơn là .dt.date sau đó pd.to_datetime
        df["Năm"] = dt_accessor.year
        df["Tháng"] = dt_accessor.month
        
        # isocalendar() là tác vụ tốn thời gian nhất, chạy riêng
        isocal = dt_accessor.isocalendar()
        df["Tuần"] = isocal.week.astype(int)
        # --- Hết phần tối ưu ---
        
    else:
        # Nếu không có ngân hàng nào được chọn, tạo DataFrame rỗng
        df = pd.DataFrame(columns=["Ngân hàng", "Thời gian", "Danh mục", "Số tiền", "Năm", "Tháng", "Tuần"])

    # 2. Tạo dữ liệu tài khoản (Accounts)
    accounts = []
    for bank in selected_banks:
        accounts.append({
            "Ngân hàng": bank,
            "Số tài khoản": f"{random.randint(100000000, 999999999)}",
            "Số dư (VNĐ)": random.randint(10_000_000, 200_000_000)
        })
    
    if accounts:
        df_accounts = pd.DataFrame(accounts)
    else:
        # Nếu không có ngân hàng nào được chọn, tạo DataFrame rỗng
        df_accounts = pd.DataFrame(columns=["Ngân hàng", "Số tài khoản", "Số dư (VNĐ)"])

    # Lưu vào session state
    st.session_state.app_data = {
        'transactions': df,
        'accounts': df_accounts
    }

# Lấy dữ liệu từ session state (luôn luôn)
df = st.session_state.app_data['transactions']
df_accounts_data = st.session_state.app_data['accounts']


# ==============================
# TAB 1: Tổng quan tài khoản
# ==============================
if page == "Tổng quan tài khoản":
    st.subheader("Tổng quan các tài khoản đã kết nối")

    if not df_accounts_data.empty:
        df_accounts = df_accounts_data.copy() # Lấy bản copy để thao tác
        total_balance = df_accounts["Số dư (VNĐ)"].sum()
        
        # Format for display
        df_accounts["Số dư (VNĐ)"] = df_accounts["Số dư (VNĐ)"].map("{:,.0f}".format)
        
        df_accounts.index = df_accounts.index + 1
        df_accounts.index.name = "STT"
        
        st.dataframe(df_accounts, use_container_width=True)
        
        st.metric("Tổng số dư các tài khoản (VNĐ)", f"{total_balance:,.0f}")
        
        st.success(f"Đã kết nối {len(selected_banks)} ngân hàng thành công.")
    else:
        st.warning("Bạn chưa chọn ngân hàng nào để kết nối.")


# ==============================
# TAB 2: Biến động thu chi
# ==============================
elif page == "Biến động thu chi":
    st.subheader("Biến động thu - chi theo thời gian")
    
    if not selected_banks:
        st.warning("Bạn cần chọn ít nhất một ngân hàng từ sidebar để xem dữ liệu.")
    elif df.empty:
        st.info("Không có dữ liệu giao dịch cho các ngân hàng đã chọn.")
    else:
        view_mode = st.radio("Xem theo:", ["Tuần", "Tháng", "Năm"], horizontal=True)

        # --- Bộ chọn thời gian cụ thể ---
        if view_mode == "Tuần":
            selected_year = st.selectbox("Chọn năm:", sorted(df["Năm"].unique(), reverse=True))
            weeks = sorted(df[df["Năm"] == selected_year]["Tuần"].unique())
            
            if weeks:
                week_options_map = {}
                week_display_list = []
                
                # Tạo danh sách hiển thị cho
                for week in weeks:
                    try:
                        # Lấy ngày T2 và CN của tuần
                        start_of_week = datetime.fromisocalendar(selected_year, week, 1)
                        end_of_week = datetime.fromisocalendar(selected_year, week, 7)
                        start_str = start_of_week.strftime('%d/%m')
                        end_str = end_of_week.strftime('%d/%m/%Y')
                        display_str = f"Tuần {week} ({start_str} - {end_str})"
                        week_options_map[display_str] = week
                        week_display_list.append(display_str)
                    except ValueError:
                        # Bỏ qua nếu có lỗi (ví dụ: tuần 53 không hợp lệ)
                        continue
                
                if not week_display_list:
                    df_filtered = pd.DataFrame(columns=df.columns) 
                    title_suffix = f"Năm {selected_year} (không có dữ liệu tuần)"
                else:
                    selected_option_str = st.selectbox("Chọn tuần:", week_display_list)
                    selected_week = week_options_map[selected_option_str]
                    title_suffix = f"{selected_option_str}"
                    df_filtered = df[(df["Năm"] == selected_year) & (df["Tuần"] == selected_week)]
                
            else:
                df_filtered = pd.DataFrame(columns=df.columns) 
                title_suffix = f"Năm {selected_year} (không có dữ liệu tuần)"

        elif view_mode == "Tháng":
            selected_year = st.selectbox("Chọn năm:", sorted(df["Năm"].unique(), reverse=True))
            months = sorted(df[df["Năm"] == selected_year]["Tháng"].unique())
            if months:
                selected_month = st.selectbox("Chọn tháng:", months)
                df_filtered = df[(df["Năm"] == selected_year) & (df["Tháng"] == selected_month)]
                title_suffix = f"Tháng {selected_month}/{selected_year}"
            else:
                df_filtered = pd.DataFrame(columns=df.columns)
                title_suffix = f"Năm {selected_year} (không có dữ liệu tháng)"

        else:  # theo năm
            selected_year = st.selectbox("Chọn năm:", sorted(df["Năm"].unique(), reverse=True))
            df_filtered = df[df["Năm"] == selected_year]
            title_suffix = f"Năm {selected_year}"

        # --- Tổng hợp ---
        total_income = int(df_filtered[df_filtered["Số tiền"] > 0]["Số tiền"].sum())
        total_expense = abs(int(df_filtered[df_filtered["Số tiền"] < 0]["Số tiền"].sum()))
        diff = total_income - total_expense

        col1, col2, col3 = st.columns(3)
        col1.metric("Tổng thu nhập (VNĐ)", f"{total_income:,.0f}")
        col2.metric("Tổng chi tiêu (VNĐ)", f"{total_expense:,.0f}")
        col3.metric("Chênh lệch (VNĐ)", f"{diff:,.0f}", delta_color="inverse")
        
        st.markdown("---")

        # --- Cảnh báo chi tiêu ---
        st.subheader(f"🔔 Cảnh báo chi tiêu (Kỳ: {view_mode.lower()})")
        if total_expense > spending_threshold:
            st.error(f"Cảnh báo! Bạn đã chi tiêu {total_expense:,.0f} VNĐ, vượt quá ngưỡng {spending_threshold:,.0f} VNĐ đã đặt cho {view_mode.lower()} này.")
        elif total_expense > 0:
            st.success(f"Tốt! Chi tiêu {total_expense:,.0f} VNĐ của bạn vẫn nằm trong ngưỡng {spending_threshold:,.0f} VNĐ.")
        else:
            st.info("Chưa có chi tiêu trong kỳ này.")
        
        st.markdown("---")

        # --- Biểu đồ ---
        if not df_filtered.empty:
            df_chart = df_filtered.copy()
            df_chart["Loại"] = df_chart["Số tiền"].apply(lambda x: "Thu nhập" if x > 0 else "Chi tiêu")
            df_chart["Giá trị tuyệt đối"] = df_chart["Số tiền"].abs()
            grouped = df_chart.groupby(["Danh mục", "Loại"])["Giá trị tuyệt đối"].sum().reset_index()

            fig = px.bar(grouped, x="Danh mục", y="Giá trị tuyệt đối", color="Loại", barmode="group",
                         title=f"Biểu đồ thu - chi theo {view_mode.lower()} ({title_suffix})")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Không có dữ liệu giao dịch trong khoảng thời gian được chọn.")

        # --- Chi tiết giao dịch ---
        with st.expander("Xem chi tiết giao dịch"):
            if not df_filtered.empty:
                df_display = df_filtered.sort_values("Thời gian", ascending=False).copy()
                
                # Format lại cột thời gian và số tiền
                df_display["Thời gian"] = df_display["Thời gian"].dt.strftime("%d/%m/%Y %H:%M:%S")
                df_display["Số tiền"] = df_display["Số tiền"].map("{:,.0f}".format)
                
                # Bỏ các cột đã dùng để lọc, không cần hiển thị
                df_display = df_display.drop(columns=["Ngày", "Năm", "Tháng", "Tuần"], errors='ignore')
                
                st.dataframe(df_display, use_container_width=True, hide_index=True)
            else:
                st.write("Không có giao dịch nào để hiển thị.")