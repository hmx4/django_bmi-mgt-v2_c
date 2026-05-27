"""處理 BMI Web 介面與 API 的各種 View 函式。"""

import csv
from decimal import Decimal, ROUND_HALF_UP  # 用 Decimal 做精準小數運算
from datetime import datetime, timedelta  # 解析使用者輸入日期，並計算快捷區間
from urllib.parse import urlencode
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.shortcuts import render, redirect, get_object_or_404  # 常用輔助函式：render、redirect、取得物件或回傳 404
from django.urls import reverse
from django.views.decorators.http import require_http_methods  # 限制 HTTP 方法（例如只允許 POST）
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_exempt  # CSRF 相關裝飾器
from django.http import JsonResponse, HttpResponse, HttpResponseBadRequest  # 回傳 JSON / CSV 或 400 錯誤
from django.core.paginator import Paginator  # 分頁工具
from django.utils import timezone
from .forms import BMIRecordForm
from .models import BMIRecord  # BMI 資料模型
from .serializers import BMICalcSerializer  # REST API 用的序列化與驗證類別


def _resolve_date_range(request):
    """解析查詢日期條件，支援手動日期、快捷區間與預設近 7 天。"""
    start_date_str = request.GET.get('start_date', '').strip()
    end_date_str = request.GET.get('end_date', '').strip()
    quick = request.GET.get('quick', '').strip()
    error_message = ''

    start_date = None
    end_date = None
    today = timezone.localdate()

    # 優先使用手動日期；若未填，則套用快捷區間；最後才使用預設近 7 天。
    if start_date_str or end_date_str:
        try:
            if start_date_str:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            if end_date_str:
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            error_message = '日期格式不正確，請使用有效日期。'
    else:
        if quick == 'today':
            start_date = today
            end_date = today
        elif quick == 'week':
            start_date = today - timedelta(days=today.weekday())
            end_date = today
        elif quick == 'month':
            start_date = today.replace(day=1)
            end_date = today
        else:
            quick = 'last7'
            start_date = today - timedelta(days=6)
            end_date = today

    if not error_message and start_date and end_date and start_date > end_date:
        error_message = '起始日期不可晚於結束日期。'

    if start_date:
        start_date_str = start_date.isoformat()
    if end_date:
        end_date_str = end_date.isoformat()

    return {
        'start_date': start_date,
        'end_date': end_date,
        'start_date_str': start_date_str,
        'end_date_str': end_date_str,
        'quick': quick,
        'error_message': error_message,
    }


def _parse_required_date_range(start_date_str, end_date_str):
    """解析刪除功能使用的起訖日期，兩者皆必填。"""
    start_date_str = (start_date_str or '').strip()
    end_date_str = (end_date_str or '').strip()

    if not start_date_str or not end_date_str:
        return None, None, '', '', '請同時選擇起始日期與結束日期。'

    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
    except ValueError:
        return None, None, start_date_str, end_date_str, '日期格式不正確，請使用有效日期。'

    if start_date > end_date:
        return None, None, start_date_str, end_date_str, '起始日期不可晚於結束日期。'

    return start_date, end_date, start_date.isoformat(), end_date.isoformat(), ''


def home(request):
    """首頁：顯示簡單介紹或導引到計算與管理頁面。"""
    # 直接渲染 home.html 模板
    return render(request, 'home.html')


@require_http_methods(["GET", "POST"])
def register_view(request):
    """使用者註冊頁。"""
    if request.user.is_authenticated:
        return redirect('bmi_mgt:home')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, '註冊成功，已自動登入。')
            return redirect('bmi_mgt:home')
    else:
        form = UserCreationForm()

    return render(request, 'register.html', {'form': form})


@require_http_methods(["GET", "POST"])
def login_view(request):
    """使用者登入頁。"""
    if request.user.is_authenticated:
        return redirect('bmi_mgt:home')

    next_url = request.GET.get('next') or request.POST.get('next') or ''
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            messages.success(request, '登入成功。')
            return redirect(next_url or 'bmi_mgt:home')
    else:
        form = AuthenticationForm(request)

    return render(request, 'login.html', {'form': form, 'next': next_url})


@require_http_methods(["POST"])
def logout_view(request):
    """使用者登出。"""
    logout(request)
    messages.info(request, '你已登出。')
    return redirect('bmi_mgt:home')


@ensure_csrf_cookie # 確保瀏覽器有 CSRF Cookie，讓前端 JavaScript 可以安全地呼叫 API
@login_required
@require_http_methods(["GET", "POST"])
def calc_bmi_page(request):
    """顯示與處理 BMI 計算頁（使用 ModelForm 驗證）。"""
    if request.method == 'POST':
        form = BMIRecordForm(request.POST)
        if form.is_valid():
            rec = form.save()
            messages.success(request, f'BMI 計算完成：{rec.bmi_value}')
            return redirect('bmi_mgt:calc')
    else:
        form = BMIRecordForm()

    return render(request, 'calc_bmi.html', {'form': form})


@login_required
def manage_records(request):
    """管理 BMI 紀錄的頁面，含資料表與分頁功能。"""
    # 取得所有 BMI 紀錄（依 models.Meta 中的 ordering 由新到舊）
    records_qs = BMIRecord.objects.all()
    # 使用 Django 的 Paginator，每頁顯示 10 筆
    paginator = Paginator(records_qs, 10)
    # 從查詢字串取得目前頁碼，例如 ?page=2；若未提供則自動為第 1 頁
    page_number = request.GET.get('page')
    # 取得分頁物件（會自動處理不合法的頁碼）
    page_obj = paginator.get_page(page_number)
    # 將當頁資料與分頁物件傳給模板
    return render(
        request,
        'manage.html',
        {'records': page_obj.object_list, 'page_obj': page_obj},
    )


@login_required
def query_records(request):
    """依起訖日期查詢 BMI 紀錄。"""
    range_info = _resolve_date_range(request)
    start_date = range_info['start_date']
    end_date = range_info['end_date']
    start_date_str = range_info['start_date_str']
    end_date_str = range_info['end_date_str']
    quick = range_info['quick']
    error_message = range_info['error_message']
    has_query = bool(start_date_str or end_date_str)

    records_qs = BMIRecord.objects.all()

    if not error_message:
        if start_date:
            records_qs = records_qs.filter(measured_at__date__gte=start_date)
        if end_date:
            records_qs = records_qs.filter(measured_at__date__lte=end_date)

    base_query_params = {
        'start_date': start_date_str,
        'end_date': end_date_str,
        'quick': quick,
    }
    base_query_params = {k: v for k, v in base_query_params.items() if v}
    query_string = urlencode(base_query_params)

    paginator = Paginator(records_qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        'query_records.html',
        {
            'records': page_obj.object_list,
            'page_obj': page_obj,
            'start_date': start_date_str,
            'end_date': end_date_str,
            'quick': quick,
            'error_message': error_message,
            'has_query': has_query,
            'query_string': query_string,
        },
    )


@login_required
def export_records_csv(request):
    """將目前查詢條件下的 BMI 紀錄匯出為 CSV。"""
    range_info = _resolve_date_range(request)
    start_date = range_info['start_date']
    end_date = range_info['end_date']
    error_message = range_info['error_message']

    if error_message:
        return HttpResponseBadRequest(error_message)

    records_qs = BMIRecord.objects.all()
    if start_date:
        records_qs = records_qs.filter(measured_at__date__gte=start_date)
    if end_date:
        records_qs = records_qs.filter(measured_at__date__lte=end_date)

    if start_date and end_date:
        filename = f'bmi_records_{start_date.isoformat()}_to_{end_date.isoformat()}.csv'
    elif start_date:
        filename = f'bmi_records_from_{start_date.isoformat()}.csv'
    elif end_date:
        filename = f'bmi_records_until_{end_date.isoformat()}.csv'
    else:
        filename = 'bmi_records_all.csv'

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write('\ufeff')

    writer = csv.writer(response)
    writer.writerow(['ID', 'Measured At', 'Height(cm)', 'Weight(kg)', 'BMI'])
    for rec in records_qs:
        writer.writerow([
            rec.id,
            rec.measured_at.strftime('%Y-%m-%d %H:%M:%S'),
            rec.height_cm,
            rec.weight_kg,
            rec.bmi_value,
        ])

    return response


@require_http_methods(["GET", "POST"])
@login_required
def delete_records_in_range(request):
    """依起訖日期批次刪除 BMI 紀錄。"""
    if request.method == 'POST':
        start_date_str = request.POST.get('start_date', '')
        end_date_str = request.POST.get('end_date', '')
    else:
        start_date_str = request.GET.get('start_date', '')
        end_date_str = request.GET.get('end_date', '')

    start_date, end_date, start_date_str, end_date_str, error_message = _parse_required_date_range(
        start_date_str,
        end_date_str,
    )

    records_qs = BMIRecord.objects.none()
    matched_count = 0
    preview_records = []
    has_query = bool(start_date_str and end_date_str)

    if not error_message and has_query:
        records_qs = BMIRecord.objects.filter(
            measured_at__date__gte=start_date,
            measured_at__date__lte=end_date,
        )
        matched_count = records_qs.count()
        preview_records = records_qs[:20]

    if request.method == 'POST' and not error_message:
        deleted_count = records_qs.count()
        if deleted_count > 0:
            records_qs.delete()

        redirect_url = (
            f"{reverse('bmi_mgt:delete_range')}?"
            f"{urlencode({'start_date': start_date_str, 'end_date': end_date_str, 'deleted_count': deleted_count})}"
        )
        return redirect(redirect_url)

    deleted_count = request.GET.get('deleted_count', '').strip()
    return render(
        request,
        'delete_range.html',
        {
            'start_date': start_date_str,
            'end_date': end_date_str,
            'error_message': error_message,
            'has_query': has_query,
            'matched_count': matched_count,
            'preview_records': preview_records,
            'deleted_count': deleted_count,
        },
    )


@require_http_methods(["GET", "POST"])
@login_required
def edit_record(request, pk: int):
    """編輯單筆 BMI 紀錄。"""
    rec = get_object_or_404(BMIRecord, pk=pk)

    if request.method == 'POST':
        page = request.POST.get('page', '').strip()
        form = BMIRecordForm(request.POST, instance=rec)
        if form.is_valid():
            form.save()
            messages.success(request, '紀錄已更新。')

            redirect_url = reverse('bmi_mgt:manage')
            if page:
                redirect_url = f'{redirect_url}?{urlencode({"page": page})}'
            return redirect(redirect_url)
    else:
        page = request.GET.get('page', '').strip()
        form = BMIRecordForm(instance=rec)

    return render(
        request,
        'edit_record.html',
        {
            'record': rec,
            'form': form,
            'page': page,
        },
    )


@require_http_methods(["POST"]) # 限制此 view 只能接受 POST 請求，其他方法會自動回傳 405 Method Not Allowed
@login_required
def delete_record(request, pk: int):
    """刪除指定主鍵 pk 的 BMI 紀錄。只允許 POST 請求。"""
    # 若找不到該主鍵會自動回傳 404
    rec = get_object_or_404(BMIRecord, pk=pk)
    # 刪除該筆紀錄
    rec.delete()
    # 刪除後重新導回管理頁面
    return redirect('bmi_mgt:manage')


@csrf_exempt # 這裡不使用 CSRF 防護，因為我們會在前端 JavaScript 中手動處理 CSRF Token；實際專案中請視情況決定是否使用
@require_http_methods(["POST"]) # 限制此 view 只能接受 POST 請求，其他方法會自動回傳 405 Method Not Allowed
def api_calc_bmi(request):
    """計算 BMI 的 API 端點。

    預期接收 JSON：{"height_cm": ..., "weight_kg": ...}
    回傳 JSON：含 bmi、量測時間與儲存後的紀錄資訊。
    """
    import json  # 只在此函式內使用，因此在此處匯入

    # 嘗試將 request.body 解析為 JSON；若失敗回傳 400 Bad Request
    try:
        data = json.loads(request.body.decode('utf-8'))
    except json.JSONDecodeError:
        return HttpResponseBadRequest('Invalid JSON')

    # 使用序列化器做欄位與邏輯驗證
    serializer = BMICalcSerializer(data=data)
    if not serializer.is_valid():
        # 驗證失敗時回傳錯誤訊息與 400 狀態碼
        return JsonResponse({'errors': serializer.errors}, status=400)

    # 從驗證過的資料中取出身高與體重
    height_cm = Decimal(serializer.validated_data['height_cm'])
    weight_kg = Decimal(serializer.validated_data['weight_kg'])
    # 轉成公尺單位：公分 / 100
    height_m = height_cm / Decimal(100)
    # BMI = 體重(kg) / 身高^2(m^2)，並四捨五入到小數第二位
    bmi = (weight_kg / (height_m * height_m)).quantize(
        Decimal('0.01'),
        rounding=ROUND_HALF_UP,
    )

    # 建立並儲存一筆新的 BMI 紀錄
    rec = BMIRecord.objects.create(
        height_cm=height_cm,
        weight_kg=weight_kg,
        bmi_value=bmi,
    )

    # 回傳 JSON 給前端，包含 BMI 值與量測時間等資訊
    return JsonResponse(
        {
            'bmi': float(bmi),  # 轉成 float 讓 JSON 序列化更單純
            'measured_at': rec.measured_at.isoformat(),
            'height_cm': float(height_cm),
            'weight_kg': float(weight_kg),
            'id': rec.id,
        },
        status=201,
    )
