// lib/screens/resume_analysis_screen.dart
// Screen 1: Resume Upload → Role Selection → Fit Score + Skill Gap display

import 'package:flutter/material.dart';
import 'package:percent_indicator/circular_percent_indicator.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';
import '../providers/analysis_provider.dart';
import '../widgets/file_upload_card.dart';
import '../widgets/section_card.dart';
import '../widgets/skill_chip.dart';
import '../widgets/global_app_bar_actions.dart';
import '../utils/app_strings.dart';
import '../models/analysis_result.dart';

class ResumeAnalysisScreen extends StatelessWidget {
  const ResumeAnalysisScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Consumer<AnalysisProvider>(
      builder: (context, provider, _) {
        final lang = provider.selectedLanguage;

        return Scaffold(
          backgroundColor: const Color(0xFFF8FAFC),
          appBar: AppBar(
            title: Text(AppStrings.of('app_title', lang)),
            actions: const [
              GlobalAppBarActions(),
            ],
          ),
          body: SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _buildStepHeader(
                  AppStrings.of('s1_step1_badge', lang),
                  AppStrings.of('s1_step1_title', lang),
                  '📄',
                ),
                const SizedBox(height: 10),
                FileUploadCard(
                  fileName: provider.selectedFileName.isNotEmpty
                      ? provider.selectedFileName
                      : null,
                  hint: AppStrings.of('s1_step1_hint', lang),
                  onSingleFilePicked: (file) {
                    provider.setSelectedFile(file);
                  },
                ),
                const SizedBox(height: 20),
                _buildStepHeader(
                  AppStrings.of('s1_step2_badge', lang),
                  AppStrings.of('s1_step2_title', lang),
                  '💼',
                ),
                const SizedBox(height: 10),
                _buildRoleDropdown(context, provider),
                const SizedBox(height: 20),

                // ── GitHub Username (optional) ─────────────────────
                _buildStepHeader(
                  AppStrings.of('s1_step3_badge', lang),
                  AppStrings.of('s1_step3_title', lang),
                  '🐙',
                ),
                const SizedBox(height: 10),
                _buildGithubField(context, provider),
                const SizedBox(height: 20),

                // ── City preference (optional) ─────────────────────
                _buildStepHeader(
                  AppStrings.of('s1_step4_badge', lang),
                  AppStrings.of('s1_step4_title', lang),
                  '📍',
                ),
                const SizedBox(height: 10),
                _buildCityDropdown(context, provider),
                const SizedBox(height: 20),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      backgroundColor: const Color(0xFF4F46E5),
                      foregroundColor: Colors.white,
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                    ),
                    icon: provider.analysisState == LoadingState.loading
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(
                              color: Colors.white,
                              strokeWidth: 2,
                            ),
                          )
                        : const Icon(Icons.analytics_outlined),
                    label: Text(
                      provider.analysisState == LoadingState.loading
                          ? AppStrings.of('s1_btn_analyzing', lang)
                          : AppStrings.of('s1_btn_analyze', lang),
                      style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                    ),
                    onPressed:
                        provider.analysisState == LoadingState.loading ||
                                provider.selectedFileName.isEmpty
                            ? null
                            : () => provider.analyzeResume(),
                  ),
                ),
                const SizedBox(height: 24),

                // ── Error State ───────────────────────────────────
                if (provider.analysisState == LoadingState.error)
                  _buildErrorCard(provider.analysisError),

                // ── Results ───────────────────────────────────────
                if (provider.analysisState == LoadingState.success &&
                    provider.analysisResult != null) ...[
                  _buildStepHeader(
                    AppStrings.of('s1_step5_badge', lang),
                    AppStrings.of('s1_step5_title', lang),
                    '📊',
                  ),
                  const SizedBox(height: 10),
                  _buildResultsSection(context, provider, lang),
                ],
              ],
            ),
          ),
        );
      },
    );
  }

  // ── Widgets ──────────────────────────────────────────────────────

  Widget _buildStepHeader(String step, String title, String emoji) {
    return Row(
      children: [
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
          decoration: BoxDecoration(
            color: const Color(0xFF4F46E5),
            borderRadius: BorderRadius.circular(20),
          ),
          child: Text(
            step,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 11,
              fontWeight: FontWeight.w700,
            ),
          ),
        ),
        const SizedBox(width: 10),
        Text(
          '$emoji $title',
          style: const TextStyle(
            fontSize: 16,
            fontWeight: FontWeight.w700,
            color: Color(0xFF111827),
          ),
        ),
      ],
    );
  }

  Widget _buildRoleDropdown(BuildContext context, AnalysisProvider provider) {
    if (provider.roles.isEmpty) {
      return const Center(child: CircularProgressIndicator());
    }
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFD1D5DB)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withAlpha(10),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<String>(
          value: provider.selectedRole.isNotEmpty
              ? provider.selectedRole
              : null,
          hint: const Text('Select a job role'),
          isExpanded: true,
          icon: const Icon(Icons.keyboard_arrow_down),
          borderRadius: BorderRadius.circular(12),
          items: provider.roles
              .map(
                (role) => DropdownMenuItem(
                  value: role,
                  child: Text(role, style: const TextStyle(fontSize: 14)),
                ),
              )
              .toList(),
          onChanged: (value) {
            if (value != null) provider.setSelectedRole(value);
          },
        ),
      ),
    );
  }

  Widget _buildResultsSection(
      BuildContext context, AnalysisProvider provider, String lang) {
    final result = provider.analysisResult!;
    final isEligible = result.recommendation == 'Yes';
    final score = result.fitScore / 100;

    return Column(
      children: [
        // ── Fit Score Card ────────────────────────────────────────
        Card(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              children: [
                Text(
                  result.candidateName,
                  style: const TextStyle(
                    fontSize: 20,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  '${AppStrings.of("s1_target_role", lang)} ${result.targetRole}',
                  style: const TextStyle(
                    color: Color(0xFF6B7280),
                    fontSize: 13,
                  ),
                ),
                const SizedBox(height: 20),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                  children: [
                    CircularPercentIndicator(
                      radius: 70,
                      lineWidth: 10,
                      percent: score.clamp(0.0, 1.0),
                      center: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Text(
                            '${result.fitScore.toStringAsFixed(1)}%',
                            style: TextStyle(
                              fontSize: 24,
                              fontWeight: FontWeight.w800,
                              color: _scoreColor(result.fitScore),
                            ),
                          ),
                          Text(
                            AppStrings.of('s1_fit_score', lang),
                            style: TextStyle(
                              fontSize: 11,
                              color: Color(0xFF6B7280),
                            ),
                          ),
                        ],
                      ),
                      progressColor: _scoreColor(result.fitScore),
                      backgroundColor: const Color(0xFFF3F4F6),
                      circularStrokeCap: CircularStrokeCap.round,
                      animation: true,
                      animationDuration: 1200,
                    ),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Container(
                          padding: const EdgeInsets.symmetric(
                              horizontal: 14, vertical: 8),
                          decoration: BoxDecoration(
                            color: isEligible
                                ? const Color(0xFFDCFCE7)
                                : const Color(0xFFFEE2E2),
                            borderRadius: BorderRadius.circular(10),
                          ),
                          child: Row(
                            children: [
                              Icon(
                                isEligible
                                    ? Icons.check_circle
                                    : Icons.cancel,
                                color: isEligible
                                    ? const Color(0xFF16A34A)
                                    : const Color(0xFFDC2626),
                                size: 18,
                              ),
                              const SizedBox(width: 6),
                              Text(
                                isEligible ? AppStrings.of('s1_eligible', lang) : AppStrings.of('s1_skill_gap', lang),
                                style: TextStyle(
                                  fontWeight: FontWeight.w700,
                                  color: isEligible
                                      ? const Color(0xFF166534)
                                      : const Color(0xFF991B1B),
                                ),
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(height: 12),
                        _infoRow(
                          Icons.work_outline,
                          result.experienceYears <= 0.0
                              ? 'Fresher (0 yrs exp)'
                              : '${result.experienceYears.toStringAsFixed(result.experienceYears.truncateToDouble() == result.experienceYears ? 0 : 1)} ${AppStrings.of("s1_exp_yrs", lang)}',
                        ),
                        _infoRow(Icons.check_circle_outline,
                            '${result.matchedSkills.length} ${AppStrings.of("s1_skills_matched", lang)}'),
                        _infoRow(Icons.cancel_outlined,
                            '${result.missingRequired.length} ${AppStrings.of("s1_core_gaps", lang)}'),
                      ],
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 8),

        // ── Matched Skills ────────────────────────────────────────
        if (result.matchedSkills.isNotEmpty)
          SectionCard(
            title: AppStrings.of('s1_matched_skills_title', lang),
            icon: Icons.check_circle_outline,
            iconColor: const Color(0xFF16A34A),
            child: Wrap(
              spacing: 8,
              runSpacing: 8,
              children: result.matchedSkills
                  .map((s) => SkillChip(label: s, type: ChipType.matched))
                  .toList(),
            ),
          ),

        // ── Missing Required Skills ───────────────────────────────
        if (result.missingRequired.isNotEmpty)
          SectionCard(
            title: AppStrings.of('s1_missing_required_title', lang),
            icon: Icons.cancel_outlined,
            iconColor: const Color(0xFFDC2626),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  AppStrings.of('s1_missing_required_subtitle', lang),
                  style: TextStyle(
                    color: Color(0xFF6B7280),
                    fontSize: 12,
                  ),
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: result.missingRequired
                      .map((s) =>
                          SkillChip(label: s, type: ChipType.missingRequired))
                      .toList(),
                ),
              ],
            ),
          ),

        // ── Missing Preferred Skills ──────────────────────────────
        if (result.missingPreferred.isNotEmpty)
          SectionCard(
            title: AppStrings.of('s1_missing_preferred_title', lang),
            icon: Icons.warning_amber_outlined,
            iconColor: const Color(0xFFD97706),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  AppStrings.of('s1_missing_preferred_subtitle', lang),
                  style: TextStyle(
                    color: Color(0xFF6B7280),
                    fontSize: 12,
                  ),
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: result.missingPreferred
                      .map((s) => SkillChip(
                          label: s, type: ChipType.missingPreferred))
                      .toList(),
                ),
              ],
            ),
          ),

        // ── XGBoost & SHAP Explainable AI Section ─────────────────
        SectionCard(
          title: AppStrings.of('s1_xai_title', lang),
          icon: Icons.psychology_outlined,
          iconColor: const Color(0xFF7C3AED),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(
                    AppStrings.of('s1_xai_prob', lang),
                    style: TextStyle(
                      fontWeight: FontWeight.w600,
                      fontSize: 14,
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                    decoration: BoxDecoration(
                      color: const Color(0xFFEDE9FE),
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: Text(
                      '${result.mlFitProbability.toStringAsFixed(1)}% (${result.mlRecommendation})',
                      style: const TextStyle(
                        fontWeight: FontWeight.w800,
                        color: Color(0xFF6D28D9),
                        fontSize: 13,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              const Text(
                'SHAP (Shapley Additive exPlanations) explains exactly which factors positively or negatively influenced the machine learning model:',
                style: TextStyle(fontSize: 12, color: Color(0xFF6B7280)),
              ),
              const SizedBox(height: 14),

              // Positive SHAP factors
              if (result.shapPositiveFactors.isNotEmpty) ...[
                Text(
                  AppStrings.of('s1_xai_positive', lang),
                  style: TextStyle(
                    fontWeight: FontWeight.w700,
                    fontSize: 13,
                    color: Color(0xFF166534),
                  ),
                ),
                const SizedBox(height: 6),
                ...result.shapPositiveFactors.map((factor) => Container(
                  margin: const EdgeInsets.only(bottom: 6),
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  decoration: BoxDecoration(
                    color: const Color(0xFFF0FDF4),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: const Color(0xFFBBF7D0)),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.trending_up, color: Color(0xFF16A34A), size: 16),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          factor.label,
                          style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w500),
                        ),
                      ),
                      Text(
                        '+${factor.impactPct.toStringAsFixed(1)}%',
                        style: const TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                          color: Color(0xFF16A34A),
                        ),
                      ),
                    ],
                  ),
                )),
                const SizedBox(height: 10),
              ],

              // Negative SHAP factors
              if (result.shapNegativeFactors.isNotEmpty) ...[
                Text(
                  AppStrings.of('s1_xai_negative', lang),
                  style: TextStyle(
                    fontWeight: FontWeight.w700,
                    fontSize: 13,
                    color: Color(0xFF991B1B),
                  ),
                ),
                const SizedBox(height: 6),
                ...result.shapNegativeFactors.map((factor) => Container(
                  margin: const EdgeInsets.only(bottom: 6),
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  decoration: BoxDecoration(
                    color: const Color(0xFFFEF2F2),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: const Color(0xFFFECACA)),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.trending_down, color: Color(0xFFDC2626), size: 16),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          factor.label,
                          style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w500),
                        ),
                      ),
                      Text(
                        '${factor.impactPct.toStringAsFixed(1)}%',
                        style: const TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                          color: Color(0xFFDC2626),
                        ),
                      ),
                    ],
                  ),
                )),
              ],
            ],
          ),
        ),

        // ── GitHub Verified Skills Card ──────────────────────────
        if (result.github != null && result.github!.hasData)
          _buildGithubCard(result.github!),

        // ── Threshold-Gated Job & Internship Discovery ───────────
        if (result.jobDiscovery != null)
          _buildJobDiscoveryCard(result.jobDiscovery!),

        // ── Gemini LLM Deep Critique & Bullet Transformations ────
        _buildDeepCritiqueSection(context, provider, lang),
      ],
    );
  }

  Widget _infoRow(IconData icon, String text) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        children: [
          Icon(icon, size: 15, color: const Color(0xFF6B7280)),
          const SizedBox(width: 5),
          Text(
            text,
            style: const TextStyle(
              fontSize: 13,
              color: Color(0xFF374151),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildErrorCard(String error) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: const Color(0xFFFEF2F2),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFFCA5A5)),
      ),
      child: Row(
        children: [
          const Icon(Icons.error_outline, color: Color(0xFFDC2626)),
          const SizedBox(width: 10),
          Expanded(
            child: Text(error,
                style: const TextStyle(color: Color(0xFF991B1B))),
          ),
        ],
      ),
    );
  }

  Color _scoreColor(double score) {
    if (score >= 75) return const Color(0xFF16A34A);
    if (score >= 60) return const Color(0xFFD97706);
    return const Color(0xFFDC2626);
  }


  // ── GitHub Username Field ──────────────────────────────────────────────────
  Widget _buildGithubField(BuildContext context, AnalysisProvider provider) {
    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFD1D5DB)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withAlpha(10),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: TextField(
        onChanged: provider.setGithubUsername,
        decoration: InputDecoration(
          hintText: 'e.g. torvalds or https://github.com/username',
          hintStyle: const TextStyle(color: Color(0xFF9CA3AF), fontSize: 13),
          prefixIcon: const Icon(Icons.code, color: Color(0xFF6B7280), size: 20),
          suffixIcon: provider.githubUsername.isNotEmpty
              ? Icon(Icons.check_circle, color: Colors.green.shade600, size: 20)
              : null,
          border: InputBorder.none,
          contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
        ),
      ),
    );
  }

  // ── City Preference Dropdown ───────────────────────────────────────────────
  Widget _buildCityDropdown(BuildContext context, AnalysisProvider provider) {
    const cities = [
      '', 'Bengaluru', 'Hyderabad', 'Pune', 'NCR', 'Mumbai', 'Chennai', 'Jaipur', 'Remote'
    ];
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFD1D5DB)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withAlpha(10),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<String>(
          value: provider.selectedCity.isEmpty ? '' : provider.selectedCity,
          isExpanded: true,
          icon: const Icon(Icons.keyboard_arrow_down),
          borderRadius: BorderRadius.circular(12),
          items: cities
              .map((c) => DropdownMenuItem(
                    value: c,
                    child: Text(c.isEmpty ? 'Any city (all India)' : c,
                        style: const TextStyle(fontSize: 14)),
                  ))
              .toList(),
          onChanged: (v) => provider.setSelectedCity(v ?? ''),
        ),
      ),
    );
  }

  // ── GitHub Result Card ─────────────────────────────────────────────────────
  Widget _buildGithubCard(GitHubResult github) {
    if (!github.hasData) return const SizedBox.shrink();
    return SectionCard(
      title: 'GitHub Profile: @${github.username}',
      icon: Icons.code,
      iconColor: const Color(0xFF24292F),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Summary row
          Row(
            children: [
              _infoChip('${github.totalRepos} repos', Icons.folder_outlined, const Color(0xFF4F46E5)),
              const SizedBox(width: 8),
              _infoChip('${github.verifiedSkills.length} skills found', Icons.verified, const Color(0xFF16A34A)),
            ],
          ),
          if (github.topLanguages.isNotEmpty) ...[
            const SizedBox(height: 10),
            const Text('Top Languages:', style: TextStyle(fontSize: 12, color: Color(0xFF6B7280))),
            const SizedBox(height: 6),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: github.topLanguages
                  .map((l) => Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(
                          color: const Color(0xFFF3F4F6),
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: Text(l, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600)),
                      ))
                  .toList(),
            ),
          ],
          if (github.verifiedSkills.isNotEmpty) ...[
            const SizedBox(height: 10),
            const Text('Verified Project Skills:', style: TextStyle(fontSize: 12, color: Color(0xFF6B7280))),
            const SizedBox(height: 6),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: github.verifiedSkills
                  .map((s) => SkillChip(label: '✓ $s', type: ChipType.matched))
                  .toList(),
            ),
          ],
          if (github.repositories.isNotEmpty) ...[
            const SizedBox(height: 12),
            const Text('Recent Repositories:', style: TextStyle(fontSize: 12, color: Color(0xFF6B7280))),
            const SizedBox(height: 6),
            ...github.repositories.take(3).map((repo) => Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Row(
                    children: [
                      const Icon(Icons.folder, size: 14, color: Color(0xFF6B7280)),
                      const SizedBox(width: 6),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(repo.name,
                                style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                            if (repo.description.isNotEmpty)
                              Text(repo.description,
                                  style: const TextStyle(fontSize: 11, color: Color(0xFF6B7280)),
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis),
                          ],
                        ),
                      ),
                      if (repo.language.isNotEmpty)
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                          decoration: BoxDecoration(
                            color: const Color(0xFFEEF2FF),
                            borderRadius: BorderRadius.circular(4),
                          ),
                          child: Text(repo.language,
                              style: const TextStyle(fontSize: 10, color: Color(0xFF4F46E5))),
                        ),
                    ],
                  ),
                )),
          ],
        ],
      ),
    );
  }

  Widget _infoChip(String label, IconData icon, Color color) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: color.withAlpha(20),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: color.withAlpha(60)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 13, color: color),
          const SizedBox(width: 4),
          Text(label, style: TextStyle(fontSize: 11, color: color, fontWeight: FontWeight.w600)),
        ],
      ),
    );
  }

  // ── Job Discovery Card ─────────────────────────────────────────────────────
  Widget _buildJobDiscoveryCard(JobDiscoveryResult jd) {
    return SectionCard(
      title: jd.unlocked ? '🎉 Jobs & Internships Unlocked!' : '🔒 Job Discovery (80% threshold)',
      icon: jd.unlocked ? Icons.work : Icons.lock_outline,
      iconColor: jd.unlocked ? const Color(0xFF16A34A) : const Color(0xFF6B7280),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Status banner
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: jd.unlocked ? const Color(0xFFF0FDF4) : const Color(0xFFFEF9C3),
              borderRadius: BorderRadius.circular(8),
              border: Border.all(
                color: jd.unlocked ? const Color(0xFFBBF7D0) : const Color(0xFFFDE68A),
              ),
            ),
            child: Row(
              children: [
                Icon(
                  jd.unlocked ? Icons.check_circle : Icons.info_outline,
                  size: 16,
                  color: jd.unlocked ? const Color(0xFF16A34A) : const Color(0xFFD97706),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    jd.message,
                    style: TextStyle(
                      fontSize: 12,
                      color: jd.unlocked ? const Color(0xFF166534) : const Color(0xFF92400E),
                    ),
                  ),
                ),
              ],
            ),
          ),

          if (jd.unlocked) ...[
            if (jd.jobs.isNotEmpty) ...[
              const SizedBox(height: 14),
              const Text(
                'Job Portals',
                style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: Color(0xFF374151)),
              ),
              const SizedBox(height: 8),
              ...jd.jobs.map((job) => _buildLinkTile(job, const Color(0xFF4F46E5))),
            ],
            if (jd.internships.isNotEmpty) ...[
              const SizedBox(height: 14),
              const Text(
                'Internship Platforms',
                style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: Color(0xFF374151)),
              ),
              const SizedBox(height: 8),
              ...jd.internships.map((job) => _buildLinkTile(job, const Color(0xFF0891B2))),
            ],
          ],
        ],
      ),
    );
  }

  Widget _buildLinkTile(JobLink link, Color color) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: InkWell(
        onTap: () async {
          final uri = Uri.tryParse(link.url);
          if (uri != null && await canLaunchUrl(uri)) {
            await launchUrl(uri, mode: LaunchMode.externalApplication);
          }
        },
        borderRadius: BorderRadius.circular(10),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
          decoration: BoxDecoration(
            color: color.withAlpha(10),
            borderRadius: BorderRadius.circular(10),
            border: Border.all(color: color.withAlpha(40)),
          ),
          child: Row(
            children: [
              Container(
                width: 32,
                height: 32,
                decoration: BoxDecoration(
                  color: color.withAlpha(20),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Icon(
                  link.type == 'internship' ? Icons.school_outlined : Icons.business_center_outlined,
                  size: 16,
                  color: color,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(link.platform,
                        style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: color)),
                    Text(link.title,
                        style: const TextStyle(fontSize: 11, color: Color(0xFF6B7280)),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis),
                  ],
                ),
              ),
              Icon(Icons.open_in_new, size: 14, color: color),
            ],
          ),
        ),
      ),
    );
  }

  // ── Gemini LLM Deep Critique & Bullet Transformations ───────────────────────
  Widget _buildDeepCritiqueSection(BuildContext context, AnalysisProvider provider, String lang) {
    final critique = provider.critiqueResult;
    final isLoading = provider.critiqueState == LoadingState.loading;
    final isError = provider.critiqueState == LoadingState.error;

    return SectionCard(
      title: AppStrings.of('s1_copilot_title', lang),
      icon: Icons.auto_awesome,
      iconColor: const Color(0xFF7C3AED),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Header info & Language Switcher
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(
                child: Text(
                  AppStrings.of('s1_copilot_powered', lang),
                  style: TextStyle(fontSize: 12, color: Color(0xFF6B7280)),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8),
                decoration: BoxDecoration(
                  color: const Color(0xFFF3F4F6),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: DropdownButton<String>(
                  value: provider.selectedLanguage,
                  underline: const SizedBox.shrink(),
                  isDense: true,
                  items: const [
                    DropdownMenuItem(value: 'en', child: Text('English', style: TextStyle(fontSize: 12))),
                    DropdownMenuItem(value: 'hi', child: Text('हिंदी', style: TextStyle(fontSize: 12))),
                  ],
                  onChanged: (val) {
                    if (val != null) {
                      provider.setSelectedLanguage(val);
                      if (critique != null) provider.fetchDeepCritique();
                    }
                  },
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),

          // If not yet loaded or idle
          if (critique == null && !isLoading) ...[
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: const Color(0xFFF5F3FF),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: const Color(0xFFDDD6FE)),
              ),
              child: Column(
                children: [
                  const Text(
                    'Get an executive critique of your resume with concrete before/after bullet rewrites tailored specifically to your target role.',
                    style: TextStyle(fontSize: 13, color: Color(0xFF4C1D95), height: 1.4),
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 12),
                  ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF7C3AED),
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                    icon: const Icon(Icons.auto_awesome, size: 18),
                    label: Text(AppStrings.of('s1_copilot_generate_btn', lang), style: const TextStyle(fontWeight: FontWeight.w700)),
                    onPressed: () => provider.fetchDeepCritique(),
                  ),
                ],
              ),
            ),
          ],

          // Loading state
          if (isLoading) ...[
            Container(
              width: double.infinity,
              padding: const EdgeInsets.symmetric(vertical: 24),
              alignment: Alignment.center,
              child: Column(
                children: [
                  const CircularProgressIndicator(color: Color(0xFF7C3AED)),
                  const SizedBox(height: 12),
                  Text(
                    AppStrings.of('s1_copilot_generating', lang),
                    style: TextStyle(fontSize: 13, color: Color(0xFF6B7280)),
                    textAlign: TextAlign.center,
                  ),
                ],
              ),
            ),
          ],

          // Error state
          if (isError) ...[
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: const Color(0xFFFEF2F2),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: const Color(0xFFFECACA)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.error_outline, color: Color(0xFFDC2626), size: 18),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      provider.critiqueError,
                      style: const TextStyle(fontSize: 12, color: Color(0xFF991B1B)),
                    ),
                  ),
                  TextButton(
                    onPressed: () => provider.fetchDeepCritique(),
                    child: const Text('Retry'),
                  ),
                ],
              ),
            ),
          ],

          // Success result presentation
          if (critique != null && !isLoading) ...[
            // Score & Role banner
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                  decoration: BoxDecoration(
                    color: const Color(0xFFEDE9FE),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Text(
                    'ATS Score: ' + (provider.atsResult != null ? provider.atsResult!.atsScore.toString() : provider.analysisResult!.fitScore.toStringAsFixed(0)) + '/100',
                    style: const TextStyle(fontWeight: FontWeight.w700, color: Color(0xFF6D28D9), fontSize: 12),
                  ),
                ),
                const SizedBox(width: 8),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                  decoration: BoxDecoration(
                    color: const Color(0xFFF3F4F6),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Text(
                    'Target: ' + provider.selectedRole,
                    style: const TextStyle(fontWeight: FontWeight.w600, color: Color(0xFF374151), fontSize: 12),
                  ),
                ),
                const Spacer(),
                IconButton(
                  tooltip: 'Re-analyze',
                  icon: const Icon(Icons.refresh, size: 18, color: Color(0xFF6B7280)),
                  onPressed: () => provider.fetchDeepCritique(),
                ),
              ],
            ),
            const SizedBox(height: 12),

            // Executive Summary
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: const Color(0xFFF9FAFB),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: const Color(0xFFE5E7EB)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(AppStrings.of('s1_copilot_exec_summary', lang), style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: Color(0xFF111827))),
                  const SizedBox(height: 6),
                  Text(critique.executiveSummary, style: const TextStyle(fontSize: 13, color: Color(0xFF4B5563), height: 1.4)),
                ],
              ),
            ),
            const SizedBox(height: 12),

            // Strengths & Weaknesses
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Strengths
                Expanded(
                  child: Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: const Color(0xFFF0FDF4),
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: const Color(0xFFBBF7D0)),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            const Icon(Icons.check_circle, color: Color(0xFF16A34A), size: 15),
                            const SizedBox(width: 6),
                            Text(AppStrings.of('s1_copilot_strengths', lang), style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12, color: Color(0xFF166534))),
                          ],
                        ),
                        const SizedBox(height: 6),
                        ...critique.strengths.map((s) => Padding(
                          padding: const EdgeInsets.only(bottom: 4),
                          child: Text('• ' + s, style: const TextStyle(fontSize: 11, color: Color(0xFF166534))),
                        )),
                      ],
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                // Weaknesses
                Expanded(
                  child: Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: const Color(0xFFFEF2F2),
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: const Color(0xFFFECACA)),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            const Icon(Icons.warning, color: Color(0xFFDC2626), size: 15),
                            const SizedBox(width: 6),
                            Text(AppStrings.of('s1_copilot_weaknesses', lang), style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12, color: Color(0xFF991B1B))),
                          ],
                        ),
                        const SizedBox(height: 6),
                        ...critique.criticalWeaknesses.map((w) => Padding(
                          padding: const EdgeInsets.only(bottom: 4),
                          child: Text('• ' + w, style: const TextStyle(fontSize: 11, color: Color(0xFF991B1B))),
                        )),
                      ],
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),

            // Missing Keywords
            if (critique.missingKeywordsToAdd.isNotEmpty) ...[
              Text(AppStrings.of('s1_copilot_keywords', lang), style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12, color: Color(0xFF374151))),
              const SizedBox(height: 6),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: critique.missingKeywordsToAdd.map((kw) => Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  decoration: BoxDecoration(
                    color: const Color(0xFFFEF3C7),
                    borderRadius: BorderRadius.circular(6),
                    border: Border.all(color: const Color(0xFFFDE68A)),
                  ),
                  child: Text(kw, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: Color(0xFF92400E))),
                )).toList(),
              ),
              const SizedBox(height: 16),
            ],

            // High-Impact Bullet Transformations (STAR/XYZ format)
            if (critique.bulletTransformations.isNotEmpty) ...[
              Text(
                AppStrings.of('s1_copilot_bullets_title', lang),
                style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: Color(0xFF111827)),
              ),
              const SizedBox(height: 4),
              Text(
                AppStrings.of('s1_copilot_bullets_desc', lang),
                style: TextStyle(fontSize: 11, color: Color(0xFF6B7280)),
              ),
              const SizedBox(height: 10),
              ...critique.bulletTransformations.map((trans) => Container(
                margin: const EdgeInsets.only(bottom: 12),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: const Color(0xFFE5E7EB)),
                  boxShadow: [
                    BoxShadow(color: Colors.black.withAlpha(5), blurRadius: 4, offset: const Offset(0, 1)),
                  ],
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Original
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                          decoration: BoxDecoration(
                            color: const Color(0xFFFEE2E2),
                            borderRadius: BorderRadius.circular(4),
                          ),
                          child: const Text('BEFORE', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: Color(0xFF991B1B))),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            trans.originalWeak,
                            style: const TextStyle(fontSize: 12, color: Color(0xFF6B7280), fontStyle: FontStyle.italic),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    // Improved
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                          decoration: BoxDecoration(
                            color: const Color(0xFFDCFCE7),
                            borderRadius: BorderRadius.circular(4),
                          ),
                          child: const Text('AFTER', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: Color(0xFF166534))),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            trans.improvedStrong,
                            style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: Color(0xFF111827)),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    // Why
                    Container(
                      padding: const EdgeInsets.all(6),
                      decoration: BoxDecoration(
                        color: const Color(0xFFF8FAFC),
                        borderRadius: BorderRadius.circular(4),
                      ),
                      child: Text(
                        '💡 Why: ' + trans.reason,
                        style: const TextStyle(fontSize: 11, color: Color(0xFF4B5563)),
                      ),
                    ),
                  ],
                ),
              )),
              const SizedBox(height: 12),
            ],

            // 5-Step Action Plan
            if (critique.actionPlan.isNotEmpty) ...[
              Text(AppStrings.of('s1_copilot_plan_title', lang), style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: Color(0xFF111827))),
              const SizedBox(height: 8),
              ...critique.actionPlan.asMap().entries.map((entry) => Padding(
                padding: const EdgeInsets.only(bottom: 6),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Container(
                      width: 20,
                      height: 20,
                      decoration: const BoxDecoration(
                        color: Color(0xFF4F46E5),
                        shape: BoxShape.circle,
                      ),
                      alignment: Alignment.center,
                      child: Text(
                        (entry.key + 1).toString(),
                        style: const TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.w700),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        entry.value,
                        style: const TextStyle(fontSize: 12, color: Color(0xFF374151), height: 1.4),
                      ),
                    ),
                  ],
                ),
              )),
            ],
          ],
        ],
      ),
    );
  }
}
