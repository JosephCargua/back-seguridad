from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.contrib.auth.models import User
from .models import Usuario
from .serializers import UserSerializer, UsuarioSerializer
from django.contrib.auth.models import Permission, Group


class CrearUsuarioViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsAdminUser]

    def create(self, request, *args, **kwargs):
        username = request.data.get('username')
        email = request.data.get('email')
        password = request.data.get('password')
        first_name = request.data.get('first_name', '')
        last_name = request.data.get('last_name', '')

        if not username or not email or not password:
            return Response({'error': 'username, email y password son requeridos'}, 
                          status=status.HTTP_400_BAD_REQUEST)

        if User.objects.filter(username=username).exists():
            return Response({'error': 'El usuario ya existe'}, 
                          status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name
        )

        usuario_obj, created = Usuario.objects.get_or_create(
            correo=email,
            defaults={'nombre': f'{first_name} {last_name}'.strip() or username, 'telefono': ''}
        )

        serializer = self.get_serializer(user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def asignar_rol(self, request, pk=None):
        user = self.get_object()
        grupo_nombre = request.data.get('grupo')

        if not grupo_nombre:
            return Response({'error': 'Debe especificar el nombre del grupo'}, 
                          status=status.HTTP_400_BAD_REQUEST)

        grupo, created = Group.objects.get_or_create(name=grupo_nombre)
        user.groups.add(grupo)

        return Response({'message': f'Usuario asignado al grupo {grupo_nombre}'})

    @action(detail=True, methods=['post'])
    def asignar_permiso(self, request, pk=None):
        user = self.get_object()
        permiso_codename = request.data.get('permiso_codename')

        if not permiso_codename:
            return Response({'error': 'Debe especificar el código del permiso'}, 
                          status=status.HTTP_400_BAD_REQUEST)

        try:
            permission = Permission.objects.get(codename=permiso_codename)
            user.user_permissions.add(permission)
            return Response({'message': f'Permiso {permiso_codename} asignado correctamente'})
        except Permission.DoesNotExist:
            return Response({'error': 'Permiso no encontrado'}, 
                          status=status.HTTP_404_NOT_FOUND)

    @action(detail=False, methods=['get'])
    def destinatarios(self, request):
        usuarios = User.objects.filter(is_active=True)
        serializer = self.get_serializer(usuarios, many=True)
        return Response(serializer.data)


class UsuarioViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Usuario.objects.all()
    serializer_class = UsuarioSerializer
    permission_classes = [IsAuthenticated]


from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, IsAdminUser


class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response({
            'id': user.id,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'username': user.username,
            'is_active': user.is_active,
        })

    def put(self, request):
        user = request.user
        user.email = request.data.get('email', user.email)
        user.first_name = request.data.get('first_name', user.first_name)
        user.last_name = request.data.get('last_name', user.last_name)
        user.save()
        
        return Response({
            'id': user.id,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'username': user.username,
        })


class AdminUsersView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        users = User.objects.all().order_by('-date_joined')
        users_data = []
        for user in users:
            users_data.append({
                'id': user.id,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'username': user.username,
                'is_active': user.is_active,
                'is_staff': user.is_staff,
                'created_at': user.date_joined.isoformat() if user.date_joined else None,
            })
        
        return Response({'users': users_data})


class AdminUpdateUserView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def put(self, request):
        user_id = request.data.get('id')
        if not user_id:
            return Response(
                {'error': 'id es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = User.objects.filter(id=user_id).first()
        if not user:
            return Response(
                {'error': 'Usuario no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

        if 'is_active' in request.data:
            user.is_active = request.data['is_active']
        if 'role' in request.data:
            role = request.data['role']
            if role == 'admin':
                user.is_staff = True
                user.is_superuser = True
            else:
                user.is_staff = False
                user.is_superuser = False

        user.save()
        
        return Response({
            'id': user.id,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'is_active': user.is_active,
            'is_staff': user.is_staff,
        })