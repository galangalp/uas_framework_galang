from rest_framework import viewsets, status, filters
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django_filters.rest_framework import DjangoFilterBackend
from datetime import date
from .models import Book, Member, Borrowing
from .serializers import (
    UserSerializer, RegisterSerializer, BookSerializer,
    MemberSerializer, BorrowingSerializer, BorrowingDetailSerializer
)

# Authentication Views
@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    """Register user baru"""
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        token, created = Token.objects.get_or_create(user=user)
        return Response({
            'token': token.key,
            'user': UserSerializer(user).data,
            'message': 'Registrasi berhasil'
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    """Login user"""
    username = request.data.get('username')
    password = request.data.get('password')
    
    if not username or not password:
        return Response({
            'error': 'Username dan password harus diisi'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    user = authenticate(username=username, password=password)
    
    if user:
        token, created = Token.objects.get_or_create(user=user)
        return Response({
            'token': token.key,
            'user': UserSerializer(user).data,
            'message': 'Login berhasil'
        })
    return Response({
        'error': 'Username atau password salah'
    }, status=status.HTTP_401_UNAUTHORIZED)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout(request):
    """Logout user"""
    try:
        request.user.auth_token.delete()
        return Response({
            'message': 'Logout berhasil'
        })
    except Exception as e:
        return Response({
            'error': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profile(request):
    """Get user profile"""
    return Response(UserSerializer(request.user).data)

# Book ViewSet
class BookViewSet(viewsets.ModelViewSet):
    """
    ViewSet untuk manajemen buku
    
    list: Menampilkan semua buku
    create: Menambah buku baru
    retrieve: Detail buku
    update: Update buku
    destroy: Hapus buku
    available: Buku yang tersedia
    """
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'author']
    ordering_fields = ['title', 'author', 'created_at']
    
    @action(detail=False, methods=['get'])
    def available(self, request):
        """Menampilkan buku yang masih tersedia"""
        books = Book.objects.all()
        available_books = []
        
        for book in books:
            borrowed = book.borrowings.filter(is_returned=False).count()
            if book.stock > borrowed:
                available_books.append(book)
        
        serializer = self.get_serializer(available_books, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def borrowings(self, request, pk=None):
        """Menampilkan riwayat peminjaman buku"""
        book = self.get_object()
        borrowings = book.borrowings.all()
        serializer = BorrowingDetailSerializer(borrowings, many=True)
        return Response(serializer.data)

# Member ViewSet
class MemberViewSet(viewsets.ModelViewSet):
    """
    ViewSet untuk manajemen member
    
    list: Menampilkan semua member
    create: Menambah member baru
    retrieve: Detail member
    update: Update member
    destroy: Hapus member
    borrowings: Riwayat peminjaman member
    """
    queryset = Member.objects.all()
    serializer_class = MemberSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'email', 'phone']
    ordering_fields = ['name', 'created_at']
    
    @action(detail=True, methods=['get'])
    def borrowings(self, request, pk=None):
        """Menampilkan riwayat peminjaman member"""
        member = self.get_object()
        borrowings = member.borrowings.all()
        serializer = BorrowingDetailSerializer(borrowings, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def active_borrowings(self, request, pk=None):
        """Menampilkan peminjaman aktif member"""
        member = self.get_object()
        borrowings = member.borrowings.filter(is_returned=False)
        serializer = BorrowingDetailSerializer(borrowings, many=True)
        return Response(serializer.data)

# Borrowing ViewSet
class BorrowingViewSet(viewsets.ModelViewSet):
    """
    ViewSet untuk manajemen peminjaman
    
    list: Menampilkan semua peminjaman
    create: Pinjam buku
    retrieve: Detail peminjaman
    update: Update peminjaman
    destroy: Hapus peminjaman
    return_book: Kembalikan buku
    active: Peminjaman aktif
    """
    queryset = Borrowing.objects.all()
    serializer_class = BorrowingSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['member', 'book', 'is_returned']
    ordering_fields = ['borrow_date', 'return_date']
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return BorrowingDetailSerializer
        return BorrowingSerializer
    
    @action(detail=True, methods=['post'])
    def return_book(self, request, pk=None):
        """Mengembalikan buku yang dipinjam"""
        borrowing = self.get_object()
        
        if borrowing.is_returned:
            return Response({
                'error': 'Buku sudah dikembalikan sebelumnya'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        borrowing.is_returned = True
        borrowing.return_date = date.today()
        borrowing.save()
        
        serializer = BorrowingDetailSerializer(borrowing)
        return Response({
            'message': 'Buku berhasil dikembalikan',
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Menampilkan peminjaman yang masih aktif"""
        active_borrowings = self.queryset.filter(is_returned=False)
        serializer = BorrowingDetailSerializer(active_borrowings, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Statistik peminjaman"""
        total = self.queryset.count()
        active = self.queryset.filter(is_returned=False).count()
        returned = self.queryset.filter(is_returned=True).count()
        
        return Response({
            'total_borrowings': total,
            'active_borrowings': active,
            'returned_borrowings': returned,
            'total_books': Book.objects.count(),
            'total_members': Member.objects.count()
            })