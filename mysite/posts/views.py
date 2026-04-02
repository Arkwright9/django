# from django.http import HttpResponse

import os
import uuid
from mysite import settings

from urllib.parse import quote
from django.http import HttpResponse

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib.auth.hashers import make_password, check_password

from django.contrib.auth.decorators import login_required

from .models import Posts
from .form import PostCreateForm
from .form2 import PostUpdateForm

# def create_post(request):
#     return HttpResponse('게시글 등록')

@login_required(login_url='auth:login')
def create_post(request):
    form = PostCreateForm()

    if request.method == 'POST':
        form = PostCreateForm(request.POST)

        if form.is_valid():
            post = form.save(commit=False)
            # post.password = make_password(form.cleaned_data['password'])
            post.created_by = request.user
            post.updated_by = request.user
            post.save()

            if request.FILES.get('uploadFile'):
                filename = uuid.uuid4().hex
                file = request.FILES.get('uploadFile')

                file_path = os.path.join(settings.MEDIA_ROOT, 'posts', str(post.id), str(filename))
                if not os.path.exists(os.path.dirname(file_path)):
                    os.makedirs(os.path.dirname(file_path))

                with open(file_path, 'wb') as f:
                    for chunk in file.chunks():
                        f.write(chunk)

                post.filename = filename
                post.original_filename = file.name
                post.save()

            messages.success(request, '게시글이 등록되었습니다.')
            return redirect("posts:read", post_id=post.id)
        else:
            messages.error(request, '게시글 등록에 실패했습니다.')

    return render(request, 'posts/create.html', {'form':form})


@login_required(login_url='auth:login')
def get_post(request, post_id):
    post = get_object_or_404(Posts, id=post_id)
    return render(request, 'posts/read.html', {'post': post})



def get_posts(request):
    page = request.GET.get('page', '1')
    posts = Posts.objects.all().order_by('-created_at')

    searchType = request.GET.get('searchType')
    searchKeyword = request.GET.get('searchKeyword')

    if searchType not in [None, ''] and searchKeyword not in [None, '']:
        if searchType == 'all':
            posts = posts.filter(
                Q(title__contains=searchKeyword) |
                Q(content__contains=searchKeyword) |
                Q(username__contains=searchKeyword)
            )
        elif searchType == 'title':
            posts = posts.filter(
                Q(title__contains=searchKeyword)
            )
        elif searchType == 'content':
            posts = posts.filter(
                Q(content__contains=searchKeyword)
            )
        elif searchType == 'username':
            posts = posts.filter(
                Q(username__contains=searchKeyword)
            )

    paginator = Paginator(posts, 10)
    page_obj = paginator.get_page(page)

    start_index = paginator.count - (paginator.per_page * (page_obj.number - 1))

    for index, _ in enumerate(page_obj, start=0):
        page_obj[index].index_number = start_index - index

    # return render(request, 'posts/list.html', {'posts': page_obj})

    return render(request, 'posts/list.html', {
        'posts': page_obj,
        'searchType': searchType,
        'searchKeyword': searchKeyword
    })


# def get_posts(request):
#     posts = Posts.objects.all().order_by('-created_at')
#     return render(request, 'posts/list.html', {'posts': posts})

# def update_post(request, post_id):
#     return HttpResponse('게시글 수정')


@login_required(login_url='auth:login')
def update_post(request, post_id):
    post = get_object_or_404(Posts, id=post_id)

    if post.created_by != request.user:
        messages.error(request, '게시글을 수정할 권한이 없습니다.')
        return redirect('posts:read', post_id=post.id)

    # post_password = post.password
    form = PostUpdateForm(instance = post)

    if request.method == 'POST':
        form = PostUpdateForm(request.POST, instance=post)

        if form.is_valid():
            # if check_password(form.cleaned_data['password'], post_password):
            #     post = form.save(commit=False)
            #     post.password = make_password(form.cleaned_data['password'])
                post.title = form.cleaned_data['title']
                post.content = form.cleaned_data['content']
                post.updated_by = request.user
                post.save()

                if request.POST.get('deleteFile'):
                    if post.filename:
                        file_path = os.path.join(settings.MEDIA_ROOT, 'posts', str(post.id), str(post.filename))
                        if os.path.exists(file_path):
                            os.remove(file_path)
                        
                        post.filename = None
                        post.original_filename = None
                        post.save()
                
                upload_file = request.FILES.get('uploadFile')
                if upload_file:
                    if post.filename:
                        file_path = os.path.join(settings.MEDIA_ROOT, 'posts', str(post.id), str(post.filename))
                        if os.path.exists(file_path):
                            os.remove(file_path)

                    filename = uuid.uuid4().hex
                    file = upload_file

                    file_path = os.path.join(settings.MEDIA_ROOT, 'posts', str(post.id), str(filename))
                    if not os.path.exists(os.path.dirname(file_path)):
                        os.makedirs(os.path.dirname(file_path))

                    with open(file_path, 'wb') as f:
                        for chunk in file.chunks():
                            f.write(chunk)
                    
                    post.filename = filename
                    post.original_filename = file.name
                    post.save()

                messages.success(request, '게시글이 수정되었습니다.')
                return redirect('posts:read', post_id=post.id)
            # else:
            #     messages.error(request, '비밀번호가 일치하지 않습니다.')
        else:
            messages.error(request, '게시글 수정에 실패했습니다.')

    return render(request, 'posts/update.html', {'form':form})

# def delete_post(request, post_id):
#     return HttpResponse('게시글 삭제')

def delete_post(request, post_id):
    post = get_object_or_404(Posts, id=post_id)
    password = request.POST.get('password')

    if request.method == 'POST':
        if check_password(password, post.password):
            if post.filename:
                file_path = os.path.join(settings.MEDIA_ROOT, 'posts', str(post.id), str(post.filename))
                if os.path.exists(file_path):
                    os.remove(file_path)


            post.delete()
            messages.success(request, '게시글이 삭제되었습니다.')
            return redirect('posts:list')
        else:
            messages.error(request, '비밀번호가 일치하지 않습니다.')
            return redirect('posts:read', post_id=post.id)
        

def download_file(request, post_id):
    post = get_object_or_404(Posts, id=post_id)
    file_path = os.path.join(settings.MEDIA_ROOT, 'posts', str(post.id), str(post.filename))

    if os.path.exists(file_path):
        with open(file_path, 'rb') as file:
            response = HttpResponse(file.read(), content_type='application/octet-stream')
            encoded_filename = quote(post.original_filename)
            response['Content-Disposition'] = f'attachment; filename*=UTF-8\'\'{encoded_filename}'
            return response
        
    return HttpResponse(status=404)

# def get_posts(request):
#     return HttpResponse('게시글 목록')

# Create your views here.
