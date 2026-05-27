"""Django 表單定義。"""

from decimal import Decimal, ROUND_HALF_UP
from django import forms
from .models import BMIRecord


class BMIRecordForm(forms.ModelForm):
    """使用 ModelForm 驗證並建立/更新 BMI 紀錄。"""

    class Meta:
        model = BMIRecord
        fields = ['height_cm', 'weight_kg']
        widgets = {
            'height_cm': forms.NumberInput(
                attrs={'step': '0.01', 'min': '50', 'max': '300', 'class': 'form-control'}
            ),
            'weight_kg': forms.NumberInput(
                attrs={'step': '0.01', 'min': '2', 'max': '500', 'class': 'form-control'}
            ),
        }

    def clean(self):
        cleaned_data = super().clean()
        h = cleaned_data.get('height_cm')
        w = cleaned_data.get('weight_kg')

        if h is None or w is None:
            return cleaned_data

        if h <= 0:
            self.add_error('height_cm', '身高必須大於 0')
        if w <= 0:
            self.add_error('weight_kg', '體重必須大於 0')
        if h < Decimal('50') or h > Decimal('300'):
            self.add_error('height_cm', '身高數值不合理（請輸入 50–300 公分）')
        if w < Decimal('2') or w > Decimal('500'):
            self.add_error('weight_kg', '體重數值不合理（請輸入 2–500 公斤）')

        return cleaned_data

    def save(self, commit=True):
        record = super().save(commit=False)
        height_cm = Decimal(self.cleaned_data['height_cm'])
        weight_kg = Decimal(self.cleaned_data['weight_kg'])
        height_m = height_cm / Decimal('100')
        record.bmi_value = (weight_kg / (height_m * height_m)).quantize(
            Decimal('0.01'),
            rounding=ROUND_HALF_UP,
        )

        if commit:
            record.save()

        return record
