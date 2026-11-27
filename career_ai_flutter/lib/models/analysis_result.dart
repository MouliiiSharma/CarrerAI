// lib/models/analysis_result.dart
// Data models for all API responses

class ShapFactor {
  final String feature;
  final String label;
  final double impactPct;
  final double actualValue;

  ShapFactor({
    required this.feature,
    required this.label,
    required this.impactPct,
    required this.actualValue,
  });

  factory ShapFactor.fromJson(Map<String, dynamic> json) {
    return ShapFactor(
      feature: json['feature'] ?? '',
      label: json['label'] ?? '',
      impactPct: (json['impact_pct'] ?? 0).toDouble(),
      actualValue: (json['actual_value'] ?? 0).toDouble(),
    );
  }
}

// ── GitHub Repository Result ───────────────────────────────────────────────────
class GitHubRepo {
  final String name;
  final String description;
  final String language;
  final List<String> topics;
  final int stars;
  final String url;

  GitHubRepo({
    required this.name,
    required this.description,
    required this.language,
    required this.topics,
    required this.stars,
    required this.url,
  });

  factory GitHubRepo.fromJson(Map<String, dynamic> json) {
    return GitHubRepo(
      name: json['name'] ?? '',
      description: json['description'] ?? '',
      language: json['language'] ?? '',
      topics: List<String>.from(json['topics'] ?? []),
      stars: json['stars'] ?? 0,
      url: json['url'] ?? '',
    );
  }
}

class GitHubResult {
  final String username;
  final List<String> verifiedSkills;
  final List<String> topLanguages;
  final int totalRepos;
  final List<GitHubRepo> repositories;
  final String? error;

  GitHubResult({
    required this.username,
    required this.verifiedSkills,
    required this.topLanguages,
    required this.totalRepos,
    required this.repositories,
    this.error,
  });

  bool get hasData => error == null && totalRepos > 0;

  factory GitHubResult.fromJson(Map<String, dynamic> json) {
    return GitHubResult(
      username: json['username'] ?? '',
      verifiedSkills: List<String>.from(json['verified_skills'] ?? []),
      topLanguages: List<String>.from(json['top_languages'] ?? []),
      totalRepos: json['total_repos'] ?? 0,
      repositories: (json['repositories'] as List<dynamic>? ?? [])
          .map((r) => GitHubRepo.fromJson(r))
          .toList(),
      error: json['error'],
    );
  }
}

// ── Job Discovery Result ───────────────────────────────────────────────────────
class JobLink {
  final String platform;
  final String title;
  final String url;
  final String type; // "job" | "internship"

  JobLink({
    required this.platform,
    required this.title,
    required this.url,
    required this.type,
  });

  factory JobLink.fromJson(Map<String, dynamic> json) {
    return JobLink(
      platform: json['platform'] ?? '',
      title: json['title'] ?? '',
      url: json['url'] ?? '',
      type: json['type'] ?? 'job',
    );
  }
}

class JobDiscoveryResult {
  final bool unlocked;
  final double fitScore;
  final double threshold;
  final String message;
  final List<JobLink> jobs;
  final List<JobLink> internships;

  JobDiscoveryResult({
    required this.unlocked,
    required this.fitScore,
    required this.threshold,
    required this.message,
    required this.jobs,
    required this.internships,
  });

  factory JobDiscoveryResult.fromJson(Map<String, dynamic> json) {
    return JobDiscoveryResult(
      unlocked: json['unlocked'] ?? false,
      fitScore: (json['fit_score'] ?? 0).toDouble(),
      threshold: (json['threshold'] ?? 80.0).toDouble(),
      message: json['message'] ?? '',
      jobs: (json['jobs'] as List<dynamic>? ?? [])
          .map((j) => JobLink.fromJson(j))
          .toList(),
      internships: (json['internships'] as List<dynamic>? ?? [])
          .map((j) => JobLink.fromJson(j))
          .toList(),
    );
  }
}

// ── Main Analysis Result ───────────────────────────────────────────────────────
class AnalysisResult {
  final String candidateName;
  final double fitScore;
  final String recommendation;
  final List<String> matchedSkills;
  final List<String> missingRequired;
  final List<String> missingPreferred;
  final double experienceYears;
  final String targetRole;

  // XGBoost & SHAP additions
  final double mlFitProbability;
  final String mlRecommendation;
  final List<ShapFactor> shapPositiveFactors;
  final List<ShapFactor> shapNegativeFactors;

  // GitHub scraper result
  final GitHubResult? github;

  // Job & Internship Discovery
  final JobDiscoveryResult? jobDiscovery;

  AnalysisResult({
    required this.candidateName,
    required this.fitScore,
    required this.recommendation,
    required this.matchedSkills,
    required this.missingRequired,
    required this.missingPreferred,
    required this.experienceYears,
    required this.targetRole,
    required this.mlFitProbability,
    required this.mlRecommendation,
    required this.shapPositiveFactors,
    required this.shapNegativeFactors,
    this.github,
    this.jobDiscovery,
  });

  factory AnalysisResult.fromJson(Map<String, dynamic> json) {
    final posList = (json['shap_positive_factors'] as List<dynamic>? ?? [])
        .map((x) => ShapFactor.fromJson(x))
        .toList();
    final negList = (json['shap_negative_factors'] as List<dynamic>? ?? [])
        .map((x) => ShapFactor.fromJson(x))
        .toList();

    GitHubResult? github;
    if (json['github'] != null) {
      github = GitHubResult.fromJson(json['github']);
    }

    JobDiscoveryResult? jobDiscovery;
    if (json['job_discovery'] != null) {
      jobDiscovery = JobDiscoveryResult.fromJson(json['job_discovery']);
    }

    return AnalysisResult(
      candidateName: json['candidate_name'] ?? 'Unknown',
      fitScore: (json['fit_score'] ?? 0).toDouble(),
      recommendation: json['recommendation'] ?? 'No',
      matchedSkills: List<String>.from(json['matched_skills'] ?? []),
      missingRequired: List<String>.from(json['missing_required'] ?? []),
      missingPreferred: List<String>.from(json['missing_preferred'] ?? []),
      experienceYears: (json['experience_years'] ?? 0).toDouble(),
      targetRole: json['target_role'] ?? '',
      mlFitProbability: (json['ml_fit_probability'] ?? json['fit_score'] ?? 0).toDouble(),
      mlRecommendation: json['ml_recommendation'] ?? json['recommendation'] ?? 'No',
      shapPositiveFactors: posList,
      shapNegativeFactors: negList,
      github: github,
      jobDiscovery: jobDiscovery,
    );
  }
}

class RoadmapStep {
  final int stepNumber;
  final String title;
  final List<String> skills;
  final String resourceName;
  final String resourceUrl;
  final String description;

  RoadmapStep({
    required this.stepNumber,
    required this.title,
    required this.skills,
    required this.resourceName,
    required this.resourceUrl,
    required this.description,
  });

  factory RoadmapStep.fromJson(Map<String, dynamic> json) {
    return RoadmapStep(
      stepNumber: json['step_number'] ?? 0,
      title: json['title'] ?? '',
      skills: List<String>.from(json['skills'] ?? []),
      resourceName: json['resource_name'] ?? '',
      resourceUrl: json['resource_url'] ?? '',
      description: json['description'] ?? '',
    );
  }
}

class RoadmapResult {
  final String role;
  final List<RoadmapStep> steps;

  RoadmapResult({required this.role, required this.steps});

  factory RoadmapResult.fromJson(Map<String, dynamic> json) {
    return RoadmapResult(
      role: json['role'] ?? '',
      steps: (json['steps'] as List<dynamic>? ?? [])
          .map((s) => RoadmapStep.fromJson(s))
          .toList(),
    );
  }
}

class AtsAiImprovements {
  final String source;
  final String executiveSummary;
  final List<String> formattingFixes;
  final List<BulletTransformation> bulletTransformations;
  final List<String> missingAtsKeywords;
  final List<String> actionPlan;

  AtsAiImprovements({
    required this.source,
    required this.executiveSummary,
    required this.formattingFixes,
    required this.bulletTransformations,
    required this.missingAtsKeywords,
    required this.actionPlan,
  });

  factory AtsAiImprovements.fromJson(Map<String, dynamic> json) {
    final rawBullets = (json['bullet_transformations'] as List<dynamic>? ?? [])
        .map((b) => BulletTransformation.fromJson(b))
        .toList();
    return AtsAiImprovements(
      source: json['source'] ?? 'CareerAI ATS Copilot',
      executiveSummary: json['executive_summary'] ?? '',
      formattingFixes: List<String>.from(json['formatting_fixes'] ?? []),
      bulletTransformations: rawBullets,
      missingAtsKeywords: List<String>.from(json['missing_ats_keywords'] ?? []),
      actionPlan: List<String>.from(json['action_plan'] ?? []),
    );
  }
}

class AtsResult {
  final int atsScore;
  final int contentScore;
  final int fontHygieneScore;
  final int keywordScore;
  final bool hasEmail;
  final bool hasPhone;
  final bool hasLinkedin;
  final bool hasGithub;
  final bool hasEducation;
  final bool hasSkills;
  final bool hasProjects;
  final bool hasExperience;
  final double keywordDensity;
  final int wordCount;
  final List<String> fontsDetected;
  final bool isFontConsistent;
  final bool hasTables;
  final List<String> suggestions;
  final AtsAiImprovements? aiImprovements;

  AtsResult({
    required this.atsScore,
    required this.contentScore,
    required this.fontHygieneScore,
    required this.keywordScore,
    required this.hasEmail,
    required this.hasPhone,
    required this.hasLinkedin,
    required this.hasGithub,
    required this.hasEducation,
    required this.hasSkills,
    required this.hasProjects,
    required this.hasExperience,
    required this.keywordDensity,
    required this.wordCount,
    required this.fontsDetected,
    required this.isFontConsistent,
    required this.hasTables,
    required this.suggestions,
    this.aiImprovements,
  });

  factory AtsResult.fromJson(Map<String, dynamic> json) {
    final fontInfo = json['font_details'] as Map<String, dynamic>? ?? {};
    final rawFonts = (fontInfo['fonts_detected'] as List<dynamic>? ?? []);
    final rawAi = json['ai_improvements'] as Map<String, dynamic>?;

    return AtsResult(
      atsScore: json['ats_score'] ?? 0,
      contentScore: json['content_score'] ?? json['ats_score'] ?? 0,
      fontHygieneScore: json['font_hygiene_score'] ?? 100,
      keywordScore: json['keyword_score'] ?? 80,
      hasEmail: json['has_email'] ?? false,
      hasPhone: json['has_phone'] ?? false,
      hasLinkedin: json['has_linkedin'] ?? false,
      hasGithub: json['has_github'] ?? false,
      hasEducation: json['has_education'] ?? false,
      hasSkills: json['has_skills'] ?? false,
      hasProjects: json['has_projects'] ?? false,
      hasExperience: json['has_experience'] ?? false,
      keywordDensity: (json['keyword_density'] ?? 0).toDouble(),
      wordCount: json['word_count'] ?? 0,
      fontsDetected: rawFonts.map((e) => e.toString()).toList(),
      isFontConsistent: fontInfo['is_font_consistent'] ?? true,
      hasTables: fontInfo['has_tables'] ?? false,
      suggestions: List<String>.from(json['suggestions'] ?? []),
      aiImprovements: rawAi != null ? AtsAiImprovements.fromJson(rawAi) : null,
    );
  }
}

class RecruiterCandidate {
  final int rank;
  final String candidateName;
  final double fitScore;
  final double mlFitProbability;
  final String recommendation;
  final List<String> matchedSkills;
  final List<String> missingRequired;
  final String topShapAdvantage;

  RecruiterCandidate({
    required this.rank,
    required this.candidateName,
    required this.fitScore,
    required this.mlFitProbability,
    required this.recommendation,
    required this.matchedSkills,
    required this.missingRequired,
    required this.topShapAdvantage,
  });

  factory RecruiterCandidate.fromJson(Map<String, dynamic> json) {
    return RecruiterCandidate(
      rank: json['rank'] ?? 0,
      candidateName: json['candidate_name'] ?? 'Unknown',
      fitScore: (json['fit_score'] ?? 0).toDouble(),
      mlFitProbability: (json['ml_fit_probability'] ?? json['fit_score'] ?? 0).toDouble(),
      recommendation: json['recommendation'] ?? 'No',
      matchedSkills: List<String>.from(json['matched_skills'] ?? []),
      missingRequired: List<String>.from(json['missing_required'] ?? []),
      topShapAdvantage: json['top_shap_advantage'] ?? '',
    );
  }
}

// ── Gemini LLM Copilot Critique Models ─────────────────────────────────────────
class BulletTransformation {
  final String section;
  final String originalWeak;
  final String improvedStrong;
  final String reason;

  BulletTransformation({
    required this.section,
    required this.originalWeak,
    required this.improvedStrong,
    required this.reason,
  });

  factory BulletTransformation.fromJson(Map<String, dynamic> json) {
    return BulletTransformation(
      section: json['section'] ?? '',
      originalWeak: json['original_weak'] ?? json['original'] ?? '',
      improvedStrong: json['improved_strong'] ?? json['ats_optimized'] ?? json['rewritten'] ?? '',
      reason: json['reason'] ?? json['explanation'] ?? json['impact_boost'] ?? '',
    );
  }
}

class ResumeCritique {
  final String source;
  final String executiveSummary;
  final List<String> strengths;
  final List<String> criticalWeaknesses;
  final List<String> missingKeywordsToAdd;
  final List<BulletTransformation> bulletTransformations;
  final Map<String, dynamic> sectionFeedback;
  final List<String> actionPlan;

  ResumeCritique({
    required this.source,
    required this.executiveSummary,
    required this.strengths,
    required this.criticalWeaknesses,
    required this.missingKeywordsToAdd,
    required this.bulletTransformations,
    required this.sectionFeedback,
    required this.actionPlan,
  });

  factory ResumeCritique.fromJson(Map<String, dynamic> json) {
    final bullets = (json['bullet_transformations'] as List<dynamic>? ?? [])
        .map((b) => BulletTransformation.fromJson(b))
        .toList();
    return ResumeCritique(
      source: json['source'] ?? 'CareerAI Copilot',
      executiveSummary: json['executive_summary'] ?? '',
      strengths: List<String>.from(json['strengths'] ?? []),
      criticalWeaknesses: List<String>.from(json['critical_weaknesses'] ?? []),
      missingKeywordsToAdd: List<String>.from(json['missing_keywords_to_add'] ?? []),
      bulletTransformations: bullets,
      sectionFeedback: json['section_by_section_feedback'] as Map<String, dynamic>? ?? {},
      actionPlan: List<String>.from(json['action_plan_to_reach_85_plus'] ?? []),
    );
  }
}

// ── Multi-Resume / Peer Comparison Models ─────────────────────────────────────
class CandidateRanking {
  final int rank;
  final String name;
  final double fitScore;
  final int atsScore;
  final String whyThisRank;
  final String biggestAdvantage;
  final String mustFix;

  CandidateRanking({
    required this.rank,
    required this.name,
    required this.fitScore,
    required this.atsScore,
    required this.whyThisRank,
    required this.biggestAdvantage,
    required this.mustFix,
  });

  factory CandidateRanking.fromJson(Map<String, dynamic> json) {
    return CandidateRanking(
      rank: json['rank'] ?? 0,
      name: json['name'] ?? '',
      fitScore: (json['fit_score'] ?? 0).toDouble(),
      atsScore: json['ats_score'] ?? 0,
      whyThisRank: json['why_this_rank'] ?? '',
      biggestAdvantage: json['biggest_advantage'] ?? '',
      mustFix: json['must_fix'] ?? '',
    );
  }
}

class MultiResumeCompareResult {
  final String winnerName;
  final String verdictHeadline;
  final String detailedComparison;
  final List<CandidateRanking> candidateRankings;
  final List<String> headToHeadTakeaways;
  final String targetRole;
  final String source;

  MultiResumeCompareResult({
    required this.winnerName,
    required this.verdictHeadline,
    required this.detailedComparison,
    required this.candidateRankings,
    required this.headToHeadTakeaways,
    required this.targetRole,
    required this.source,
  });

  factory MultiResumeCompareResult.fromJson(Map<String, dynamic> json) {
    final ranks = (json['candidate_rankings'] as List<dynamic>? ?? [])
        .map((r) => CandidateRanking.fromJson(r))
        .toList();
    return MultiResumeCompareResult(
      winnerName: json['winner_name'] ?? 'Candidate 1',
      verdictHeadline: json['verdict_headline'] ?? '',
      detailedComparison: json['detailed_comparison'] ?? '',
      candidateRankings: ranks,
      headToHeadTakeaways: List<String>.from(json['head_to_head_takeaways'] ?? []),
      targetRole: json['target_role'] ?? '',
      source: json['source'] ?? 'CareerAI Copilot',
    );
  }
}
