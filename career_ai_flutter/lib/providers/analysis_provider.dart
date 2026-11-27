// lib/providers/analysis_provider.dart
// Global app state using Provider — holds results for all 4 screens.
// Cross-platform: uses PlatformFile (withData: true) for web and native support.

import 'package:flutter/material.dart';
import 'package:file_picker/file_picker.dart';
import '../models/analysis_result.dart';
import '../services/api_service.dart';

enum LoadingState { idle, loading, success, error }

class AnalysisProvider extends ChangeNotifier {
  final ApiService _api = ApiService();

  // ── Shared State ───────────────────────────────────────────────
  List<String> _roles = [];
  String _selectedRole = '';
  PlatformFile? _selectedFile;
  String _selectedFileName = '';

  // GitHub & City fields (for analysis enrichment)
  String _githubUsername = '';
  String _selectedCity = '';

  // ── Analysis Screen State ──────────────────────────────────────
  AnalysisResult? analysisResult;
  LoadingState analysisState = LoadingState.idle;
  String analysisError = '';

  // ── Roadmap Screen State ───────────────────────────────────────
  RoadmapResult? roadmapResult;
  LoadingState roadmapState = LoadingState.idle;
  String roadmapError = '';

  // ── ATS Screen State ───────────────────────────────────────────
  AtsResult? atsResult;
  LoadingState atsState = LoadingState.idle;
  String atsError = '';

  // ── Recruiter Screen State ─────────────────────────────────────
  List<RecruiterCandidate> recruiterCandidates = [];
  List<PlatformFile> recruiterFiles = [];
  List<String> recruiterFileNames = [];
  LoadingState recruiterState = LoadingState.idle;
  String recruiterError = '';
  String recruiterExportCsv = '';
  String customJdTitle = '';

  // ── Gemini LLM Copilot Critique State ──────────────────────────
  ResumeCritique? critiqueResult;
  LoadingState critiqueState = LoadingState.idle;
  String critiqueError = '';

  // ── Multi-Resume / Friend Comparison State ─────────────────────
  MultiResumeCompareResult? compareResult;
  List<PlatformFile> compareFiles = [];
  List<String> compareFileNames = [];
  PlatformFile? compareSlot1;
  PlatformFile? compareSlot2;
  PlatformFile? compareSlot3;
  LoadingState compareState = LoadingState.idle;
  String compareError = '';

  // ── Gemini API Key State ───────────────────────────────────────
  bool isApiKeyConfigured = false;
  String maskedApiKey = '';
  String apiKeyMessage = '';

  // ── Language Selection (en / hi) ───────────────────────────────
  String selectedLanguage = 'en';

  // ── Getters ────────────────────────────────────────────────────
  List<String> get roles => _roles;
  String get selectedRole => _selectedRole;
  PlatformFile? get selectedFile => _selectedFile;
  String get selectedFileName => _selectedFileName;
  String get githubUsername => _githubUsername;
  String get selectedCity => _selectedCity;

  // ── Actions ────────────────────────────────────────────────────

  Future<void> loadRoles() async {
    if (_roles.isNotEmpty) return;
    try {
      _roles = await _api.fetchRoles();
      if (_roles.isNotEmpty) _selectedRole = _roles.first;
      notifyListeners();
    } catch (e) {
      _roles = _fallbackRoles();
      _selectedRole = _roles.first;
      notifyListeners();
    }
  }

  void setSelectedRole(String role) {
    _selectedRole = role;
    notifyListeners();
  }

  void setSelectedFile(PlatformFile file) {
    _selectedFile = file;
    _selectedFileName = file.name;
    analysisResult = null;
    atsResult = null;
    analysisState = LoadingState.idle;
    atsState = LoadingState.idle;
    notifyListeners();
  }

  void setGithubUsername(String username) {
    _githubUsername = username;
    notifyListeners();
  }

  void setSelectedCity(String city) {
    _selectedCity = city;
    notifyListeners();
  }

  void setRecruiterFiles(List<PlatformFile> files) {
    recruiterFiles = files;
    recruiterFileNames = files.map((f) => f.name).toList();
    recruiterCandidates = [];
    recruiterState = LoadingState.idle;
    notifyListeners();
  }

  void setCompareFiles(List<PlatformFile> files) {
    compareFiles = files.take(3).toList();
    compareFileNames = compareFiles.map((f) => f.name).toList();
    compareSlot1 = files.isNotEmpty ? files[0] : null;
    compareSlot2 = files.length > 1 ? files[1] : null;
    compareSlot3 = files.length > 2 ? files[2] : null;
    compareResult = null;
    compareState = LoadingState.idle;
    notifyListeners();
  }

  void setCompareSlot(int slotIndex, PlatformFile? file) {
    if (slotIndex == 0) compareSlot1 = file;
    if (slotIndex == 1) compareSlot2 = file;
    if (slotIndex == 2) compareSlot3 = file;

    compareFiles = [compareSlot1, compareSlot2, compareSlot3].whereType<PlatformFile>().toList();
    compareFileNames = compareFiles.map((f) => f.name).toList();
    compareResult = null;
    compareState = LoadingState.idle;
    notifyListeners();
  }

  void setSelectedLanguage(String lang) {
    selectedLanguage = lang;
    notifyListeners();
  }

  // ── Gemini API Key Actions ─────────────────────────────────────
  Future<void> loadApiKeyStatus() async {
    try {
      final res = await _api.getApiKeyStatus();
      isApiKeyConfigured = res['configured'] == true;
      maskedApiKey = res['masked'] ?? '';
      apiKeyMessage = res['message'] ?? '';
      notifyListeners();
    } catch (_) {}
  }

  Future<String?> saveApiKey(String key) async {
    try {
      final res = await _api.saveApiKey(key);
      isApiKeyConfigured = true;
      maskedApiKey = res['status']?['masked'] ?? '';
      apiKeyMessage = res['message'] ?? 'API Key saved successfully!';
      notifyListeners();
      return null;
    } catch (e) {
      return e.toString();
    }
  }

  Future<Map<String, dynamic>> testApiKey(String key) async {
    return await _api.testApiKey(key);
  }

  // ── API Calls ──────────────────────────────────────────────────

  Future<void> analyzeResume() async {
    if (_selectedFile == null || _selectedRole.isEmpty) return;
    analysisState = LoadingState.loading;
    analysisError = '';
    notifyListeners();

    try {
      analysisResult = await _api.analyzeResume(
        resumeFile: _selectedFile!,
        targetRole: _selectedRole,
        githubUsername: _githubUsername.isNotEmpty ? _githubUsername : null,
        city: _selectedCity.isNotEmpty ? _selectedCity : null,
        lang: selectedLanguage,
      );
      analysisState = LoadingState.success;
    } catch (e) {
      analysisError = e.toString();
      analysisState = LoadingState.error;
    }
    notifyListeners();
  }

  Future<void> fetchRoadmap() async {
    if (_selectedRole.isEmpty) return;
    roadmapState = LoadingState.loading;
    roadmapError = '';
    notifyListeners();

    try {
      roadmapResult = await _api.fetchRoadmap(_selectedRole, lang: selectedLanguage);
      roadmapState = LoadingState.success;
    } catch (e) {
      roadmapError = e.toString();
      roadmapState = LoadingState.error;
    }
    notifyListeners();
  }

  Future<void> checkAts() async {
    if (_selectedFile == null) return;
    atsState = LoadingState.loading;
    atsError = '';
    notifyListeners();

    try {
      atsResult = await _api.checkAts(
        _selectedFile!,
        targetRole: _selectedRole.isNotEmpty ? _selectedRole : 'Software Engineer',
        lang: selectedLanguage,
      );
      atsState = LoadingState.success;
    } catch (e) {
      atsError = e.toString();
      atsState = LoadingState.error;
    }
    notifyListeners();
  }

  Future<void> batchRankResumes() async {
    if (recruiterFiles.isEmpty || _selectedRole.isEmpty) return;
    recruiterState = LoadingState.loading;
    recruiterError = '';
    notifyListeners();

    try {
      final res = await _api.batchRankResumes(
        resumeFiles: recruiterFiles,
        targetRole: _selectedRole,
      );
      recruiterCandidates = List<RecruiterCandidate>.from(res['candidates']);
      recruiterExportCsv = res['export_csv'] ?? '';
      recruiterState = LoadingState.success;
    } catch (e) {
      recruiterError = e.toString();
      recruiterState = LoadingState.error;
    }
    notifyListeners();
  }

  Future<void> batchRankCustomJd(String jdText) async {
    if (recruiterFiles.isEmpty || jdText.trim().isEmpty) return;
    recruiterState = LoadingState.loading;
    recruiterError = '';
    notifyListeners();

    try {
      final res = await _api.batchRankCustomJd(
        resumeFiles: recruiterFiles,
        jdText: jdText,
      );
      recruiterCandidates = res['candidates'];
      recruiterExportCsv = res['export_csv'] ?? '';
      customJdTitle = res['jd_title'] ?? 'Custom Job Description';
      recruiterState = LoadingState.success;
    } catch (e) {
      recruiterError = e.toString();
      recruiterState = LoadingState.error;
    }
    notifyListeners();
  }

  // ── Gemini LLM Copilot Deep Critique ───────────────────────────
  Future<void> fetchDeepCritique() async {
    if (_selectedFile == null || _selectedRole.isEmpty) return;
    critiqueState = LoadingState.loading;
    critiqueError = '';
    notifyListeners();

    try {
      critiqueResult = await _api.getDeepCritique(
        resumeFile: _selectedFile!,
        targetRole: _selectedRole,
        lang: selectedLanguage,
      );
      critiqueState = LoadingState.success;
    } catch (e) {
      critiqueError = e.toString();
      critiqueState = LoadingState.error;
    }
    notifyListeners();
  }

  // ── Multi-Resume / Friend Comparison ───────────────────────────
  Future<void> compareResumes() async {
    if (compareFiles.length < 2 || _selectedRole.isEmpty) return;
    compareState = LoadingState.loading;
    compareError = '';
    notifyListeners();

    try {
      compareResult = await _api.compareMultipleResumes(
        resumeFiles: compareFiles,
        targetRole: _selectedRole,
        lang: selectedLanguage,
      );
      compareState = LoadingState.success;
    } catch (e) {
      compareError = e.toString();
      compareState = LoadingState.error;
    }
    notifyListeners();
  }

  // ── Fallback static roles if server is unreachable ─────────────
  List<String> _fallbackRoles() => [
        'Data Scientist',
        'Machine Learning Engineer',
        'Data Analyst',
        'Data Engineer',
        'NLP Engineer',
        'Computer Vision Engineer',
        'AI Engineer',
        'Deep Learning Engineer',
        'Frontend Developer',
        'Backend Developer',
        'Full Stack Developer',
        'Mobile App Developer',
        'Cloud Engineer',
        'DevOps Engineer',
        'Site Reliability Engineer',
        'QA Engineer',
        'Cybersecurity Analyst',
        'Product Manager',
        'UI/UX Designer',
        'Business Analyst',
        'Blockchain Developer',
        'Embedded Systems Engineer',
      ];
}
