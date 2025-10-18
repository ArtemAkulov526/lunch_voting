class AppVersionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.app_build_version = request.headers.get('X-Build-Version') or request.META.get('HTTP_X_BUILD_VERSION')
        return self.get_response(request)
