"""bmi_mgt 應用的 URL 設定。"""

from django.urls import path  # 用來定義 URL 與 view 的對應關係
from . import views  # 匯入同資料夾底下的 views 模組

# 設定 URL 反向解析用的命名空間，例如 {% url 'bmi_mgt:home' %}
app_name = 'bmi_mgt'


urlpatterns = [
    # 首頁：顯示說明或導引按鈕
    path('', views.home, name='home'),
    # Auth：註冊、登入、登出
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    # 計算 BMI 的表單與結果頁面（前端透過 fetch 呼叫 API）
    path('calc/', views.calc_bmi_page, name='calc'),
    # 管理 BMI 紀錄（表格 + 分頁）
    path('manage/', views.manage_records, name='manage'),
    # 依起訖日期查詢 BMI 紀錄
    path('query/', views.query_records, name='query'),
    # 依目前查詢條件匯出 CSV
    path('query/export-csv/', views.export_records_csv, name='export_csv'),
    # 依起訖日期批次刪除 BMI 紀錄
    path('delete-range/', views.delete_records_in_range, name='delete_range'),
    # 修改單筆紀錄
    path('records/<int:pk>/edit/', views.edit_record, name='edit'),
    # 刪除單筆紀錄，使用主鍵 pk
    path('records/<int:pk>/delete/', views.delete_record, name='delete'),
    # 提供前端 AJAX 呼叫的 BMI 計算 API（回傳 JSON）
    path('api/calc-bmi/', views.api_calc_bmi, name='api_calc_bmi'),
]
