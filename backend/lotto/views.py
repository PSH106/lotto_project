import random
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import LottoTicket, LottoResult, UserProfile


def generate_numbers():
    return sorted(random.sample(range(1, 46), 6))


@login_required(login_url='login')
def index(request):
    latest_result = LottoResult.objects.last()
    current_round = (latest_result.id + 1) if latest_result else 1
    
    if not hasattr(request.user, 'profile'):
        UserProfile.objects.create(user=request.user)
    profile = request.user.profile
    error_message = None

    if request.method == 'POST':
        if profile.balance < 1000:
            error_message = "잔액이 부족합니다! 로또는 한 게임당 1,000원입니다."
        else:
            if 'auto' in request.POST:
                numbers = generate_numbers()
                LottoTicket.objects.create(
                    user=request.user,
                    numbers=",".join(map(str, numbers)),
                    is_auto=True,
                    round_number=current_round
                )
                profile.balance -= 1000
                profile.save()
                return redirect('/')

            elif 'manual' in request.POST:
                try:
                    num_keys = ['num1', 'num2', 'num3', 'num4', 'num5', 'num6']
                    parsed_numbers = sorted([int(request.POST.get(key, 0)) for key in num_keys])
                    if len(parsed_numbers) == 6 and len(set(parsed_numbers)) == 6 and all(0 < n < 46 for n in parsed_numbers):
                        db_numbers = ",".join(map(str, parsed_numbers))
                        LottoTicket.objects.create(
                            user=request.user,
                            numbers=db_numbers,
                            is_auto=False,
                            round_number=current_round
                        )
                        profile.balance -= 1000
                        profile.save()
                        return redirect('/')
                    else:
                        error_message = "중복 없는 1~45 사이의 숫자 6개를 정확히 입력해 주세요."
                except (ValueError, TypeError):
                    error_message = "올바른 숫자 형식이 아닙니다."

    tickets = LottoTicket.objects.filter(user=request.user).order_by('-id')
    ticket_results = []
    
    total_spent = tickets.count() * 1000
    total_won = 0
    stats_counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 0: 0}
    active_count = 0

    all_results = LottoResult.objects.all()
    results_map = {res.id: set(map(int, res.winning_numbers.split(','))) for res in all_results}

    # 등수 라벨 매핑 구조 정의
    rank_labels = {1: "🥇 1등", 2: "🥈 2등", 3: "🥉 3등", 4: "🎖️ 4등", 5: "🎖️ 5등", 0: "낙첨"}

    for ticket in tickets:
        if ticket.round_number in results_map:
            if ticket.rank > 0:
                status_text = f"{rank_labels[ticket.rank]} ({ticket.winning_amount:,}원) 당첨!"
                stats_counts[ticket.rank] += 1
                total_won += ticket.winning_amount
            else:
                status_text = "낙첨"
                stats_counts[0] += 1
        else:
            status_text = "추첨 대기"
            active_count += 1

        ticket_results.append({
            'ticket': ticket,
            'status_text': status_text,
        })

    roi = round(((total_won - total_spent) / total_spent) * 100, 1) if total_spent > 0 else 0

    return render(request, 'lotto/index.html', {
        'ticket_results': ticket_results,
        'latest_result': latest_result,
        'current_round': current_round,
        'balance': profile.balance,
        'error_message': error_message,
        'stats': {
            'spent': total_spent,
            'won': total_won,
            'roi': roi,
            'count_1': stats_counts[1],
            'count_2': stats_counts[2],
            'count_3': stats_counts[3],
            'count_4': stats_counts[4],
            'count_5': stats_counts[5],
            'count_0': stats_counts[0],
            'active': active_count
        }
    })


def draw_lotto(request):
    if request.method == 'POST':
        # [추가 설명] 관리자가 화면에서 수정한 등위별 총 당첨금 예산을 받아옵니다.
        p1 = int(request.POST.get('prize_1', 28978263000))
        p2 = int(request.POST.get('prize_2', 4829710550))
        p3 = int(request.POST.get('prize_3', 4829711002))
        p4 = int(request.POST.get('prize_4', 8336300000))
        p5 = int(request.POST.get('prize_5', 13581220000))

        winning_numbers = generate_numbers()
        bonus = random.choice([n for n in range(1, 46) if n not in winning_numbers])
        winning_set = set(winning_numbers)

        next_round = (LottoResult.objects.last().id + 1) if LottoResult.objects.exists() else 1

        # 1차 통계 추출을 위해 가상으로 티켓을 순회하며 당첨수 집계
        target_tickets = LottoTicket.objects.filter(round_number=next_round)
        c1, c2, c3, c4, c5 = 0, 0, 0, 0, 0
        ticket_ranks = {}

        for ticket in target_tickets:
            try:
                ticket_set = set(map(int, ticket.numbers.split(',')))
                matched_count = len(ticket_set & winning_set)
                
                rank = 0
                if matched_count == 6: rank = 1; c1 += 1
                elif matched_count == 5 and bonus in ticket_set: rank = 2; c2 += 1
                elif matched_count == 5: rank = 3; c3 += 1
                elif matched_count == 4: rank = 4; c4 += 1
                elif matched_count == 3: rank = 5; c5 += 1
                
                ticket_ranks[ticket.id] = rank
            except ValueError:
                ticket_ranks[ticket.id] = 0

        # 결과 레코드 생성 및 자동 집계 수 탑재
        result = LottoResult.objects.create(
            winning_numbers=",".join(map(str, winning_numbers)),
            bonus_number=bonus,
            total_prize_1=p1, total_prize_2=p2, total_prize_3=p3, total_prize_4=p4, total_prize_5=p5,
            count_1=c1, count_2=c2, count_3=c3, count_4=c4, count_5=c5
        )

        # 1게임당 당첨금 동적 연산 알고리즘 (당첨자 수가 있을 때 나누기)
        # 이미지 가이드에 맞춰 4등과 5등은 균등 고정 상금(5만, 5천)으로 세팅하고, 1~3등은 유동 분배합니다.
        each_1 = (p1 // c1) if c1 > 0 else 0
        each_2 = (p2 // c2) if c2 > 0 else 0
        each_3 = (p3 // c3) if c3 > 0 else 0
        each_4 = 50000
        each_5 = 5000

        # 실 상금 유저 지급 정산 실행
        for ticket in target_tickets:
            rank = ticket_ranks.get(ticket.id, 0)
            ticket.rank = rank
            if rank == 1: ticket.winning_amount = each_1
            elif rank == 2: ticket.winning_amount = each_2
            elif rank == 3: ticket.winning_amount = each_3
            elif rank == 4: ticket.winning_amount = each_4
            elif rank == 5: ticket.winning_amount = each_5
            else: ticket.winning_amount = 0
            ticket.save()

            if ticket.rank > 0 and ticket.user:
                prof, _ = UserProfile.objects.get_or_create(user=ticket.user)
                prof.balance += ticket.winning_amount
                prof.save()

    return redirect('/admin-dashboard/' if request.GET.get('next') == 'admin' else '/')


def admin_dashboard(request):
    if request.method == 'POST' and 'charge_user' in request.POST:
        user_id = request.POST.get('user_id')
        amount = int(request.POST.get('amount', 0))
        target_profile, _ = UserProfile.objects.get_or_create(user_id=user_id)
        target_profile.balance += amount
        target_profile.save()
        return redirect('/admin-dashboard/')

    all_tickets = LottoTicket.objects.all().order_by('-id')
    all_results = LottoResult.objects.all().order_by('-id')
    latest_result = LottoResult.objects.last()
    users = User.objects.all().select_related('profile')
    
    total_sales = all_tickets.count()
    total_revenue = total_sales * 1000

    return render(request, 'lotto/admin_dashboard.html', {
        'all_tickets': all_tickets,
        'all_results': all_results,
        'latest_result': latest_result,
        'total_sales': total_sales,
        'total_revenue': total_revenue,
        'users': users,
    })


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('index')
    else:
        form = AuthenticationForm()
    return render(request, 'lotto/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


def signup_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('index')
    else:
        form = UserCreationForm()
    return render(request, 'lotto/signup.html', {'form': form})


def lotto_result_api(request, round_id):
    try:
        res = LottoResult.objects.get(id=round_id)
        return JsonResponse({
            'success': True,
            'round_id': res.id,
            'winning_numbers': res.winning_numbers,
            'bonus_number': res.bonus_number,
            'draw_date': res.draw_date.strftime('%Y.%m.%d'),
            # API 확장: 시각화 테이블 갱신을 위해 상금 데이터 배열을 JSON으로 전송
            'total_prize_1': res.total_prize_1, 'count_1': res.count_1,
            'total_prize_2': res.total_prize_2, 'count_2': res.count_2,
            'total_prize_3': res.total_prize_3, 'count_3': res.count_3,
            'total_prize_4': res.total_prize_4, 'count_4': res.count_4,
            'total_prize_5': res.total_prize_5, 'count_5': res.count_5,
        })
    except LottoResult.DoesNotExist:
        return JsonResponse({'success': False, 'message': '존재하지 않는 회차입니다.'})