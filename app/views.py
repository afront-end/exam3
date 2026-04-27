from django.views.generic import *
from django.shortcuts import redirect, render,get_object_or_404
from django.core.mail import send_mail
from django.urls import reverse_lazy
from .models import *
from .forms import *
from django.contrib.auth.mixins import LoginRequiredMixin,UserPassesTestMixin
from django.http import JsonResponse



class RegisterView(CreateView):
    model = User
    form_class = RegisterForm
    template_name = 'auth/register.html'
    success_url = reverse_lazy('verify')

    def form_valid(self, form):
        user = form.save(commit=False)
        user.is_active = False
        user.set_password(form.cleaned_data['password'])
        user.save()
        
        user.generate_code()
        send_mail(
            'Your activation code!',
            f'Your code: {user.auth_code}',
            'admin@tubeclone.com',
            [user.email],
            fail_silently=False,
        )
        
        self.request.session['user_id'] = user.id
        return super().form_valid(form)

class VerifyView(FormView):
    template_name = 'auth/verify.html'
    form_class = VerifyForm
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        user_id = self.request.session.get('user_id')
        user = User.objects.get(id=user_id)
        code = form.cleaned_data.get('code')

        if user.auth_code == code:
            user.is_active = True
            user.is_verified = True
            user.save()
            return super().form_valid(form)
        else:
            form.add_error('code', 'Неверный код активации')
            return self.form_invalid(form)
        

class VideoListView(ListView):
    model = Video
    template_name = 'index.html'
    context_object_name = 'videos'

    def get_queryset(self):
        query = self.request.GET.get('q')
        if query:
            return Video.objects.filter(title__icontains=query)
        return Video.objects.all()

class VideoDetailView(DetailView):
    model = Video
    template_name = 'video_detail.html'
    context_object_name = 'video'

    def get_object(self):
        obj = super().get_object()
        viewed_videos = self.request.session.get('viewed_videos', [])

        if obj.id not in viewed_videos:
            obj.views += 1
            obj.save()
            viewed_videos.append(obj.id)
            self.request.session['viewed_videos'] = viewed_videos
            self.request.session.modified = True 
            
        return obj
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        video = self.get_object()
        context['comments'] = self.object.comments.all().select_related('author')
        context['comment_form'] = CommentForm()
        if self.request.user.is_authenticated:
            context['is_subscribed'] = video.author.subscribers.filter(user=self.request.user).exists()
            context['user_liked'] = self.object.likes.filter(user=self.request.user).exists()
        else:
            context['is_subscribed'] = False
        context['recommendations'] = Video.objects.exclude(id=self.object.id).order_by('?')[:10]
        return context

    def post(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        self.object = self.get_object()
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.video = self.object
            comment.author = request.user
            comment.save()
            return redirect('video_detail', pk=self.object.pk)
        return self.get(request, *args, **kwargs)

class VideoCreateView(LoginRequiredMixin, CreateView):

    model = Video
    fields = ['title', 'description', 'file', 'thumbnail']
    template_name = 'video_form.html'
    success_url = reverse_lazy('home')

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)
    

class ToggleLikeView(LoginRequiredMixin, View):
    def post(self, request, pk):
        video = Video.objects.get(pk=pk)
        like_obj, created = Like.objects.get_or_create(user=request.user, video=video)
        
        if not created:
            like_obj.delete()
            liked = False
        else:
            liked = True
            
        return JsonResponse({
            'liked': liked,
            'count': video.likes.count()
        })
    

class MyContentListView(LoginRequiredMixin, ListView):
    model = Video
    template_name = 'my_content.html'
    context_object_name = 'user_videos'

    def get_queryset(self):
        # Фильтруем видео: только те, где автор — текущий юзер
        return Video.objects.filter(author=self.request.user).order_by('-created_at')
    
class ToggleSubscribeView(LoginRequiredMixin, View):
    def post(self, request, author_id):
        author = get_object_or_404(User, id=author_id)
        if request.user == author:
            return JsonResponse({'error': 'На самого себя нельзя'}, status=400)
            
        sub, created = Subscription.objects.get_or_create(user=request.user, author=author)
        
        if not created:
            sub.delete()
            subscribed = False
        else:
            subscribed = True
            
        return JsonResponse({
            'subscribed': subscribed,
            'count': author.subscribers.count()
        })

class VideoUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Video
    fields = ['title', 'description', 'thumbnail']
    template_name = 'video_form.html' 
    success_url = reverse_lazy('my_content')
    def test_func(self):
        video = self.get_object()
        return self.request.user == video.author

class VideoDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Video
    template_name = 'video_confirm_delete.html'
    success_url = '/' 

    def test_func(self):
        video = self.get_object()
        return self.request.user == video.author
    

class UserProfileView(DetailView):
    model = User
    template_name = 'user_profile.html'
    context_object_name = 'profile_user' # Называем так, чтобы не путать с request.user

    def get_object(self):
        # Ищем пользователя по username из URL
        return get_object_or_404(User, username=self.kwargs.get('username'))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Получаем все видео этого пользователя
        context['user_videos'] = Video.objects.filter(author=self.get_object()).order_by('-created_at')
        
        # Проверяем подписку, если текущий зритель залогинен
        if self.request.user.is_authenticated:
            context['is_subscribed'] = self.get_object().subscribers.filter(user=self.request.user).exists()
        
        return context
    

class SubscriptionsListView(LoginRequiredMixin, ListView):
    model = Video
    template_name = 'subscriptions.html'
    context_object_name = 'subscription_videos'
    paginate_by = 24

    def get_queryset(self):
        # 1. Получаем ID всех авторов, на которых подписан юзер через твою модель
        subscribed_ids = Subscription.objects.filter(
            user=self.request.user
        ).values_list('author_id', flat=True)
        
        # 2. Возвращаем видео этих авторов
        return Video.objects.filter(
            author_id__in=subscribed_ids
        ).select_related('author').order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Достаем объекты авторов для «кружочков» в шапке
        context['subscribed_authors'] = [
            sub.author for sub in Subscription.objects.filter(
                user=self.request.user
            ).select_related('author')
        ]
        return context