from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate
from django.contrib.auth import logout
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET
from django.contrib import messages
from .forms import PostForm
from .models import Post
from django.db.models import Q
from django.http import JsonResponse

@login_required
def profile(request):
    posts = Post.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'core/profile.html', {'posts': posts})


def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account created successfully. You can now log in.')
            return redirect('login')
    else:
        form = UserCreationForm()
    return render(request, 'core/register.html', {'form': form})

@login_required
def create_post(request):
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.user = request.user  
            post.save()
            return redirect('home')
        else:
            print()(form.errors)  # Debugging line to print form errors
    else:
        form = PostForm()
    return render(request, 'core/create_post.html', {'form': form})


@login_required
def home(request):
    posts = Post.objects.all().select_related('user').prefetch_related('comments')
    users = User.objects.all()

    # Filters
    search_query = request.GET.get('search', '')
    sort_order = request.GET.get('sort', 'latest')
    media_type = request.GET.get('media', 'all')
    username_filter = request.GET.get('user', '')

    if search_query:
        posts = posts.filter(content__icontains=search_query)

    if media_type == 'with-image':
        posts = posts.exclude(image='')
    elif media_type == 'text-only':
        posts = posts.filter(image='')

    if username_filter:
        posts = posts.filter(user__username=username_filter)

    if sort_order == 'latest':
        posts = posts.order_by('-created_at')
    elif sort_order == 'oldest':
        posts = posts.order_by('created_at')

    return render(request, 'core/home.html', {'posts': posts, 'users': users})


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect('home')  # change 'home' if your home URL is different
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'core/login.html')

@require_GET
def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def edit_post(request, pk):
    post = get_object_or_404(Post, pk=pk, user=request.user)

    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            return redirect('home')
    else:
        form = PostForm(instance=post)

    return render(request, 'core/edit_post.html', {'form': form})

@login_required
def delete_post(request, pk):
    post = get_object_or_404(Post, pk=pk, user=request.user)

    if request.method == 'POST':
        post.delete()
        messages.success(request, 'Post deleted successfully.')
        return redirect('home')

    return render(request, 'core/delete_post.html', {'post': post})

@login_required
def like_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.user in post.likes.all():
        post.likes.remove(request.user)
        liked = False
    else:
        post.likes.add(request.user)
        liked = True
    
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'liked': liked,
            'total_likes': post.total_likes(),
        })
    return redirect('home')

@login_required
def comment_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.method == 'POST':
        comment = request.POST.get('comment')
        if comment:
            post.comments.create(user=request.user, content=comment)
            messages.success(request, 'Comment added successfully.')
        else:
            messages.error(request, 'Comment cannot be empty.')
    return redirect('home')