from django.contrib import admin
from django.shortcuts import redirect
from django.urls import path
from .models import LottoTicket, LottoResult
from .views import generate_numbers  # 기존 views.py의 번호 생성 함수를 가져옵니다.
import random

@admin.register(LottoTicket)
class LottoTicketAdmin(admin.ModelAdmin):
    # [추가 설명] 관리자 페이지의 목록(테이블)에 보여줄 필드들을 지정합니다. (판매 내역 확인)
    list_display = ('id', 'numbers', 'is_auto', 'purchase_date')
    # [추가 설명] 자동/수동 여부나 구매 날짜로 필터링할 수 있는 기능을 우측에 제공합니다.
    list_filter = ('is_auto', 'purchase_date')


@admin.register(LottoResult)
class LottoResultAdmin(admin.ModelAdmin):
    # [추가 설명] 당첨 내역 확인 목록에 보여줄 필드들을 지정합니다.
    list_display = ('id', 'winning_numbers', 'bonus_number', 'draw_date')
    
    # [추가 설명] 장고 Admin 페이지 위에 커스텀 버튼(추첨 기능)을 달기 위해 템플릿을 확장합니다.
    change_list_template = "admin/lotto_result_change_list.html"

    # [추가 설명] Admin 전용 URL 라우팅을 추가하여 '추첨 실행' 주소를 매핑합니다.
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('draw-admin/', self.admin_site.admin_view(self.draw_lotto_admin), name='draw-lotto-admin'),
        ]
        return custom_urls + urls

    # [추가 설명] 관리자 페이지에서 버튼을 눌렀을 때 실제로 추첨을 수행하고 저장하는 함수입니다.
    def draw_lotto_admin(self, request):
        winning_numbers = generate_numbers()
        bonus = random.choice([n for n in range(1, 46) if n not in winning_numbers])

        LottoResult.objects.create(
            winning_numbers=",".join(map(str, winning_numbers)),
            bonus_number=bonus
        )
        self.message_user(request, "🎉 성공적으로 로또 추첨이 완료되었습니다!")
        return redirect("..")