// lib/services/api_service.dart
// All FastAPI REST calls are centralized here.
// Fully cross-platform: works on Flutter Web, Windows, Android, and iOS.

import 'package:dio/dio.dart';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/foundation.dart';
import '../models/analysis_result.dart';

class ApiService {
  // ----------------------------------------------------------------
  // Dynamic Base URL:
  // - In Flutter Web Release: defaults to '' (same origin as backend)
  // - In Debug Mode or Native: defaults to 'http://127.0.0.1:8000'
  // - Override anytime via: --dart-define=BACKEND_URL=https://your-api.com
  // ----------------------------------------------------------------
  static String get baseUrl {
    const fromEnv = String.fromEnvironment('BACKEND_URL');
    if (fromEnv.isNotEmpty) return fromEnv;
    if (kIsWeb && kReleaseMode) {
      return '';
    }
    return 'http://127.0.0.1:8000';
  }

  static const String BASE_URL = 'http://127.0.0.1:8000';

  final Dio _dio = Dio(
    BaseOptions(
      baseUrl: baseUrl,
      connectTimeout: const Duration(seconds: 60),
      receiveTimeout: const Duration(seconds: 120),
      headers: {'Accept': 'application/json'},
    ),
  );

  // Helper to create MultipartFile from PlatformFile (bytes-first for Web, path fallback for Desktop)
  Future<MultipartFile> _createMultipart(PlatformFile file) async {
    if (file.bytes != null) {
      return MultipartFile.fromBytes(
        file.bytes!,
        filename: file.name,
      );
    } else if (file.path != null) {
      return await MultipartFile.fromFile(
        file.path!,
        filename: file.name,
      );
    }
    throw Exception('File data could not be read. Please try selecting the file again.');
  }

  // ── 1. Fetch all 22 job roles ──────────────────────────────────
  Future<List<String>> fetchRoles() async {
    try {
      final response = await _dio.get('/api/roles');
      final List<dynamic> roles = response.data['roles'];
      return roles.cast<String>();
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  // ── 2. Analyze a resume against a chosen role ──────────────────
  Future<AnalysisResult> analyzeResume({
    required PlatformFile resumeFile,
    required String targetRole,
    String? githubUsername,
    String? city,
    String lang = 'en',
  }) async {
    try {
      final multipart = await _createMultipart(resumeFile);
      final Map<String, dynamic> fields = {
        'file': multipart,
        'role': targetRole,
        'lang': lang,
      };
      if (githubUsername != null && githubUsername.trim().isNotEmpty) {
        fields['github_username'] = githubUsername.trim();
      }
      if (city != null && city.trim().isNotEmpty) {
        fields['city'] = city.trim();
      }
      final formData = FormData.fromMap(fields);
      final response = await _dio.post('/api/analyze', data: formData);
      return AnalysisResult.fromJson(response.data);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  // ── 2b. Scrape GitHub profile independently ────────────────────
  Future<GitHubResult> scrapeGitHub(String username) async {
    try {
      final formData = FormData.fromMap({'github_username': username.trim()});
      final response = await _dio.post('/api/github/scrape', data: formData);
      return GitHubResult.fromJson(response.data);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  // ── 2c. Get job/internship links (threshold-gated) ─────────────
  Future<JobDiscoveryResult> unlockJobs({
    required String role,
    required double fitScore,
    String? city,
  }) async {
    try {
      final Map<String, dynamic> params = {
        'role': role,
        'fit_score': fitScore,
      };
      if (city != null && city.trim().isNotEmpty) {
        params['city'] = city.trim();
      }
      final response = await _dio.get('/api/jobs/unlock', queryParameters: params);
      return JobDiscoveryResult.fromJson(response.data);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  // ── 3. Fetch career roadmap for a role ─────────────────────────
  Future<RoadmapResult> fetchRoadmap(String role, {String lang = 'en'}) async {
    try {
      final response = await _dio.get(
        '/api/roadmap',
        queryParameters: {'role': role, 'lang': lang},
      );
      return RoadmapResult.fromJson(response.data);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  // ── 4. ATS compatibility check ─────────────────────────────────
  Future<AtsResult> checkAts(
    PlatformFile resumeFile, {
    String targetRole = 'Software Engineer',
    String lang = 'en',
  }) async {
    try {
      final multipart = await _createMultipart(resumeFile);
      final formData = FormData.fromMap({
        'file': multipart,
        'role': targetRole,
        'lang': lang,
      });
      final response = await _dio.post('/api/ats-check', data: formData);
      return AtsResult.fromJson(response.data);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  // ── 4b. Settings & Gemini API Key Management ───────────────────
  Future<Map<String, dynamic>> getApiKeyStatus() async {
    try {
      final response = await _dio.get('/api/settings/api-key-status');
      return Map<String, dynamic>.from(response.data);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  Future<Map<String, dynamic>> saveApiKey(String key) async {
    try {
      final response = await _dio.post('/api/settings/api-key', data: {'api_key': key});
      return Map<String, dynamic>.from(response.data);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  Future<Map<String, dynamic>> testApiKey(String key) async {
    try {
      final response = await _dio.post('/api/settings/test-key', data: {'api_key': key});
      return Map<String, dynamic>.from(response.data);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  // ── 5. Recruiter batch ranking ─────────────────────────────────
  Future<Map<String, dynamic>> batchRankResumes({
    required List<PlatformFile> resumeFiles,
    required String targetRole,
  }) async {
    try {
      final List<MultipartFile> files = [];
      for (final file in resumeFiles) {
        files.add(await _createMultipart(file));
      }

      final formData = FormData.fromMap({
        'files': files,
        'role': targetRole,
      });

      final response =
          await _dio.post('/api/recruiter/batch-rank', data: formData);
      final List<dynamic> candidates = response.data['candidates'];
      return {
        'candidates': candidates.map((c) => RecruiterCandidate.fromJson(c)).toList(),
        'export_csv': response.data['export_csv'] ?? '',
      };
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  // ── 6. Recruiter custom JD ranking ─────────────────────────────
  Future<Map<String, dynamic>> batchRankCustomJd({
    required List<PlatformFile> resumeFiles,
    required String jdText,
  }) async {
    try {
      final List<MultipartFile> files = [];
      for (final file in resumeFiles) {
        files.add(await _createMultipart(file));
      }

      final formData = FormData.fromMap({
        'files': files,
        'jd_text': jdText,
      });

      final response =
          await _dio.post('/api/recruiter/custom-jd-rank', data: formData);
      final List<dynamic> candidates = response.data['candidates'];
      return {
        'jd_title': response.data['jd_title'],
        'required_skills': List<String>.from(response.data['parsed_required_skills'] ?? []),
        'candidates': candidates.map((c) => RecruiterCandidate.fromJson(c)).toList(),
        'export_csv': response.data['export_csv'],
      };
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  // ── 7. Gemini LLM Deep Resume Critique ─────────────────────────
  Future<ResumeCritique> getDeepCritique({
    required PlatformFile resumeFile,
    required String targetRole,
    String lang = 'en',
  }) async {
    try {
      final multipart = await _createMultipart(resumeFile);
      final formData = FormData.fromMap({
        'file': multipart,
        'role': targetRole,
        'lang': lang,
      });

      final response = await _dio.post('/api/copilot/critique', data: formData);
      final critiqueData = response.data['critique'] as Map<String, dynamic>;
      return ResumeCritique.fromJson(critiqueData);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  // ── 8. Multi-Resume & Friend Comparison (2-3 resumes) ──────────
  Future<MultiResumeCompareResult> compareMultipleResumes({
    required List<PlatformFile> resumeFiles,
    required String targetRole,
    String lang = 'en',
  }) async {
    try {
      final List<MultipartFile> files = [];
      for (final file in resumeFiles) {
        files.add(await _createMultipart(file));
      }

      final formData = FormData.fromMap({
        'files': files,
        'role': targetRole,
        'lang': lang,
      });

      final response = await _dio.post('/api/copilot/compare-resumes', data: formData);
      return MultiResumeCompareResult.fromJson(response.data);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  // ── 9. Bullet Point Rewriting with Gemini LLM ──────────────────
  Future<List<Map<String, dynamic>>> rewriteBullets({
    required List<String> bullets,
    required String targetRole,
    String lang = 'en',
  }) async {
    try {
      final response = await _dio.post('/api/llm/rewrite-bullets', data: {
        'bullets': bullets,
        'target_role': targetRole,
        'lang': lang,
      });
      return List<Map<String, dynamic>>.from(response.data['rewritten_bullets'] ?? []);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  // ── Error handler ───────────────────────────────────────────────
  String _handleError(DioException e) {
    if (e.type == DioExceptionType.connectionTimeout ||
        e.type == DioExceptionType.receiveTimeout) {
      return 'Connection timed out. Make sure the FastAPI backend is running on http://127.0.0.1:8000';
    }
    if (e.type == DioExceptionType.connectionError) {
      return 'Cannot reach the backend server. Make sure uvicorn is running: uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000';
    }
    return e.response?.data?['detail'] ??
        'An unexpected error occurred (${e.response?.statusCode}).';
  }
}
