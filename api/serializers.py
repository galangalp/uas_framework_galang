from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Book, Member, Borrowing

# User Serializers
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    password2 = serializers.CharField(write_only=True, min_length=6)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password', 'password2']
    
    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError({"password": "Password tidak cocok"})
        return data
    
    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        return user

# Book Serializer
class BookSerializer(serializers.ModelSerializer):
    total_borrowed = serializers.SerializerMethodField()
    available_stock = serializers.SerializerMethodField()
    
    class Meta:
        model = Book
        fields = ['id', 'title', 'author', 'stock', 'total_borrowed', 
                  'available_stock', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
    
    def get_total_borrowed(self, obj):
        return obj.borrowings.filter(is_returned=False).count()
    
    def get_available_stock(self, obj):
        borrowed = obj.borrowings.filter(is_returned=False).count()
        return obj.stock - borrowed

# Member Serializer
class MemberSerializer(serializers.ModelSerializer):
    total_borrowings = serializers.SerializerMethodField()
    active_borrowings = serializers.SerializerMethodField()
    
    class Meta:
        model = Member
        fields = ['id', 'name', 'email', 'phone', 'address', 
                  'total_borrowings', 'active_borrowings', 'created_at']
        read_only_fields = ['created_at']
    
    def get_total_borrowings(self, obj):
        return obj.borrowings.count()
    
    def get_active_borrowings(self, obj):
        return obj.borrowings.filter(is_returned=False).count()

# Borrowing Serializer
class BorrowingSerializer(serializers.ModelSerializer):
    member_name = serializers.CharField(source='member.name', read_only=True)
    member_email = serializers.CharField(source='member.email', read_only=True)
    book_title = serializers.CharField(source='book.title', read_only=True)
    book_author = serializers.CharField(source='book.author', read_only=True)
    
    class Meta:
        model = Borrowing
        fields = ['id', 'member', 'member_name', 'member_email', 
                  'book', 'book_title', 'book_author', 
                  'borrow_date', 'return_date', 'is_returned', 'notes']
        read_only_fields = ['borrow_date']
    
    def validate(self, data):
        # Cek apakah sedang create (bukan update)
        if not self.instance:
            book = data.get('book')
            # Cek stok tersedia
            borrowed_count = Borrowing.objects.filter(
                book=book, 
                is_returned=False
            ).count()
            
            available = book.stock - borrowed_count
            
            if available <= 0:
                raise serializers.ValidationError({
                    "book": "Buku tidak tersedia (stok habis)"
                })
        
        return data

class BorrowingDetailSerializer(serializers.ModelSerializer):
    member_detail = MemberSerializer(source='member', read_only=True)
    book_detail = BookSerializer(source='book', read_only=True)
    
    class Meta:
        model = Borrowing
        fields = ['id', 'member', 'member_detail', 'book', 'book_detail',
                  'borrow_date', 'return_date', 'is_returned','notes']
