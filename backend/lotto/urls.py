from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('draw/', views.draw_lotto, name='draw_lotto'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('signup/', views.signup_view, name='signup'),
    
    # [추가 설명] 프론트엔드 자바스크립트가 특정 회차 번호를 요청할 때 사용할 API 주소입니다.
    path('api/lotto-result/<int:round_id>/', views.lotto_result_api, name='lotto_result_api'),
]