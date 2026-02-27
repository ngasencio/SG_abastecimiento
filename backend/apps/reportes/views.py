from rest_framework.views import APIView
from rest_framework.response import Response

class DashboardBasicoView(APIView):
    def get(self, request):
        return Response({"status": "Dashboard de reportes en construcción"})
