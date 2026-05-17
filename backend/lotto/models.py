from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    balance = models.IntegerField(default=50000)

    def __str__(self):
        return f"{self.user.username}의 자산: {self.balance}원"

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()


class LottoTicket(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tickets', null=True, blank=True)
    numbers = models.CharField(max_length=50)
    is_auto = models.BooleanField(default=False)
    purchase_date = models.DateTimeField(auto_now_add=True)
    round_number = models.IntegerField(default=1)
    rank = models.IntegerField(default=0)
    winning_amount = models.IntegerField(default=0) # 최종 정산된 1게임당 상금 저장

    def __str__(self):
        return f"{self.user.username if self.user else '비회원'} - {self.numbers} ({self.rank}등)"


class LottoResult(models.Model):
    winning_numbers = models.CharField(max_length=50)
    bonus_number = models.IntegerField()
    draw_date = models.DateTimeField(auto_now_add=True)

    # [추가 설명] 관리자가 설정할 등위별 총 당첨금 (기본값은 제공해주신 이미지 기준 근사치 세팅)
    total_prize_1 = models.BigIntegerField(default=28978263000)
    total_prize_2 = models.BigIntegerField(default=4829710550)
    total_prize_3 = models.BigIntegerField(default=4829711002)
    total_prize_4 = models.BigIntegerField(default=8336300000)
    total_prize_5 = models.BigIntegerField(default=13581220000)

    # [추가 설명] 추첨 시 시스템이 자동으로 집계할 당첨 게임 수
    count_1 = models.IntegerField(default=0)
    count_2 = models.IntegerField(default=0)
    count_3 = models.IntegerField(default=0)
    count_4 = models.IntegerField(default=0)
    count_5 = models.IntegerField(default=0)

    def __str__(self):
        return f"제 {self.id}회차 결과"