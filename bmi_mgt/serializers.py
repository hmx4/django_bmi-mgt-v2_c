"""REST API 使用的序列化與驗證邏輯。"""

from rest_framework import serializers  # DRF 提供的序列化與驗證工具


class BMICalcSerializer(serializers.Serializer):
    """用於接收前端傳來的身高與體重資料。"""

    # 身高欄位，最多 5 位數字，小數 2 位，例如 170.50
    height_cm = serializers.DecimalField(max_digits=5, decimal_places=2)
    # 體重欄位，設定同上
    weight_kg = serializers.DecimalField(max_digits=5, decimal_places=2)

    def validate(self, data):
        """跨欄位整體驗證（同時檢查身高與體重的合理範圍）。"""
        h = data['height_cm']
        w = data['weight_kg']
        # 基本正數檢查
        if h <= 0:
            raise serializers.ValidationError('身高必須大於 0')
        if w <= 0:
            raise serializers.ValidationError('體重必須大於 0')
        # 身高合理區間檢查
        if h < 50 or h > 300:
            raise serializers.ValidationError('身高數值不合理（請輸入 50–300 公分）')
        # 體重合理區間檢查
        if w < 2 or w > 500:
            raise serializers.ValidationError('體重數值不合理（請輸入 2–500 公斤）')
        # 驗證通過，回傳整理後的資料
        return data
