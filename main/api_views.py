from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.decorators import (
    api_view, authentication_classes, permission_classes,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from main.models import Award, Education, Experience, Project
from main.permissions import (
    IsEducationOwnerOrReadOnly,
    IsExperienceOwnerOrEditorOrReadOnly, IsPortfolioOwnerOrEditorOrReadOnly, IsPortfolioOwnerOrReadOnly,
)
from main.serializers import (
    AwardQuerySerializer, AwardSerializer, EducationSerializer,
    ExperienceQuerySerializer, ExperienceSerializer,
    ProjectSerializer,
)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def api_logout(request):
    if request.auth is not None:
        request.auth.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)

@api_view(["GET", "HEAD", "POST"])
@permission_classes([IsPortfolioOwnerOrReadOnly])
def project_list(request):
    if request.method in ("GET", "HEAD"):
        projects = Project.objects.prefetch_related("starred_by").order_by("title", "id")
        title = request.query_params.get("title", "").strip()
        if title:
            projects = projects.filter(title__icontains=title)
        serializer = ProjectSerializer(
            projects, many=True, context={"request": request},
        )
        return Response(serializer.data)

    serializer = ProjectSerializer(data=request.data, context={"request": request})
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data, status=status.HTTP_201_CREATED)

@api_view(["GET", "HEAD", "PUT", "PATCH", "DELETE"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsPortfolioOwnerOrReadOnly])
def project_detail(request, project_id):
    project = get_object_or_404(
        Project.objects.prefetch_related("starred_by"), pk=project_id,
    )
    if request.method in ("GET", "HEAD"):
        serializer = ProjectSerializer(project, context={"request": request})
        return Response(serializer.data)

    if request.method == "DELETE":
        project.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = ProjectSerializer(
        project, data=request.data, partial=request.method == "PATCH",
        context={"request": request},
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)

@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def project_star(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.starred_by.filter(pk=request.user.pk).exists():
        project.starred_by.remove(request.user)
    else:
        project.starred_by.add(request.user)
    serializer = ProjectSerializer(project, context={"request": request})
    return Response(serializer.data)


@api_view(["GET", "HEAD", "POST"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsEducationOwnerOrReadOnly])
def education_list(request):
    if request.method == "POST":
        serializer = EducationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    education = Education.objects.order_by("-started_year", "institusi", "id")
    return Response(EducationSerializer(education, many=True).data)


@api_view(["GET", "HEAD"])
@permission_classes([AllowAny])
def education_detail(request, education_id):
    education = get_object_or_404(Education, pk=education_id)
    return Response(EducationSerializer(education).data)


@api_view(["GET", "HEAD", "POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsPortfolioOwnerOrEditorOrReadOnly])
def award_list(request):
    if request.method in ("GET", "HEAD"):
        query = AwardQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        filters = query.validated_data
        # Pola Tutorial 07: ambil relasi sekali untuk seluruh kartu, hindari N+1.
        awards = Award.objects.prefetch_related("liked_by")
        if filters["q"]:
            awards = awards.filter(title__icontains=filters["q"])
        if "year" in filters:
            awards = awards.filter(year=filters["year"])
        # Whitelist mencegah field arbitrer dipakai untuk pengurutan.
        ordering = {
            "-year": ("-year", "title", "id"),
            "year": ("year", "title", "id"),
            "title": ("title", "-year", "id"),
        }
        awards = awards.order_by(*ordering[filters["ordering"]])
        return Response(AwardSerializer(
            awards, many=True, context={"request": request},
        ).data)

    serializer = AwardSerializer(data=request.data, context={"request": request})
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["GET", "HEAD", "PUT", "PATCH", "DELETE"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsPortfolioOwnerOrEditorOrReadOnly])
def award_detail(request, award_id):
    award = get_object_or_404(Award.objects.prefetch_related("liked_by"), pk=award_id)
    if request.method in ("GET", "HEAD"):
        return Response(AwardSerializer(award, context={"request": request}).data)
    if request.method == "DELETE":
        award.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = AwardSerializer(
        award, data=request.data, partial=request.method == "PATCH",
        context={"request": request},
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def award_star(request, award_id):
    """Toggle Like memakai akun session, tidak menerima ID pemberi dari payload."""
    award = get_object_or_404(Award, pk=award_id)
    if award.liked_by.filter(pk=request.user.pk).exists():
        award.liked_by.remove(request.user)
    else:
        award.liked_by.add(request.user)
    return Response(AwardSerializer(award, context={"request": request}).data)


@api_view(["GET", "HEAD", "POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsExperienceOwnerOrEditorOrReadOnly])
def experience_list(request):
    if request.method in ("GET", "HEAD"):
        query = ExperienceQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        filters = query.validated_data
        experiences = Experience.objects.prefetch_related("starred_by").order_by("-started_at", "id")
        if filters["q"]:
            experiences = experiences.filter(title__icontains=filters["q"])
        if filters["category"]:
            experiences = experiences.filter(category=filters["category"])
        return Response(ExperienceSerializer(
            experiences, many=True, context={"request": request},
        ).data)

    # request.data juga membaca multipart untuk thumbnail tanpa mengubah pola API tutorial.
    serializer = ExperienceSerializer(data=request.data, context={"request": request})
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["GET", "HEAD", "PUT", "PATCH", "DELETE"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsExperienceOwnerOrEditorOrReadOnly])
def experience_detail(request, experience_id):
    experience = get_object_or_404(Experience.objects.prefetch_related("starred_by"), pk=experience_id)
    if request.method in ("GET", "HEAD"):
        return Response(ExperienceSerializer(experience, context={"request": request}).data)
    if request.method == "DELETE":
        experience.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = ExperienceSerializer(
        experience, data=request.data, partial=request.method == "PATCH",
        context={"request": request},
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def experience_star(request, experience_id):
    experience = get_object_or_404(Experience, pk=experience_id)
    if experience.starred_by.filter(pk=request.user.pk).exists():
        experience.starred_by.remove(request.user)
    else:
        experience.starred_by.add(request.user)
    return Response(ExperienceSerializer(experience, context={"request": request}).data)
