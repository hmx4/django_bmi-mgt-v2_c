"""與 BMI 紀錄相關的資料模型。"""

from django.db import models  # Django ORM 提供的模型基底類別


class BMIRecord(models.Model):
    """儲存單次 BMI 量測結果的資料表。"""

    # 量測時間，自動填入建立紀錄的時間
    measured_at = models.DateTimeField(auto_now_add=True)
    # 身高（公分），使用 Decimal 以避免浮點誤差
    height_cm = models.DecimalField(max_digits=5, decimal_places=2)
    # 體重（公斤），同樣使用 Decimal
    weight_kg = models.DecimalField(max_digits=5, decimal_places=2)
    # 計算出來的 BMI 值
    bmi_value = models.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        """模型的額外設定。"""
        # 預設依量測時間由新到舊排序
        ordering = ['-measured_at']

    def __str__(self) -> str:
        """在後台或除錯時顯示紀錄內容的文字格式。"""
        return f'{self.measured_at:%Y-%m-%d %H:%M} | H:{self.height_cm} W:{self.weight_kg} BMI:{self.bmi_value}'
