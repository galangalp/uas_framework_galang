from django.contrib import admin
from .models import Book, Member, Borrowing

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'author', 'stock', 'created_at']
    list_filter = ['author', 'created_at']
    search_fields = ['title', 'author']
    ordering = ['-created_at']

@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'email', 'phone', 'created_at']
    search_fields = ['name', 'email', 'phone']
    ordering = ['name']

@admin.register(Borrowing)
class BorrowingAdmin(admin.ModelAdmin):
    list_display = ['id', 'member', 'book', 'borrow_date', 'return_date', 'is_returned']
    list_filter = ['is_returned', 'borrow_date']
    search_fields = ['member_name', 'book_title']
    ordering = ['-borrow_date']

