// lib/screens/ats_checker_screen.dart
// Screen 3: ATS Resume Compatibility Score + LLM Deep Improvement Diagnostic

import 'package:flutter/material.dart';
import 'package:percent_indicator/linear_percent_indicator.dart';
import 'package:provider/provider.dart';
import '../providers/analysis_provider.dart';
import '../models/analysis_result.dart';
import '../widgets/file_upload_card.dart';
import '../widgets/section_card.dart';
import '../widgets/global_app_bar_actions.dart';
import '../utils/app_strings.dart';

class AtsCheckerScreen extends StatelessWidget {
  const AtsCheckerScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<AnalysisProvider>();
    final lang = provider.selectedLanguage;

    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: AppBar(
        title: Text(AppStrings.of('s3_ats_title', lang)),
        actions: const [
          GlobalAppBarActions(),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // ── Info Banner ───────────────────────────────────
            _buildInfoBanner(lang),
            const SizedBox(height: 16),

            // ── File Upload ───────────────────────────────────
            FileUploadCard(
              fileName: provider.selectedFileName.isNotEmpty
                  ? provider.selectedFileName
                  : null,
              hint: AppStrings.of('s1_step1_hint', lang),
              onSingleFilePicked: provider.setSelectedFile,
            ),
            const SizedBox(height: 16),

            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                style: ElevatedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(vertical: 14),
                  backgroundColor: const Color(0xFF4F46E5),
                  foregroundColor: Colors.white,
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                ),
                icon: provider.atsState == LoadingState.loading
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(
                          color: Colors.white,
                          strokeWidth: 2,
                        ),
                      )
                    : const Icon(Icons.fact_check_outlined),
                label: Text(
                  provider.atsState == LoadingState.loading
                      ? AppStrings.of('s3_btn_checking', lang)
                      : AppStrings.of('s3_btn_check', lang),
                  style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                ),
                onPressed:
                    provider.atsState == LoadingState.loading ||
                            provider.selectedFileName.isEmpty
                        ? null
                        : () => provider.checkAts(),
              ),
            ),
            const SizedBox(height: 20),

            if (provider.atsState == LoadingState.error)
              _buildErrorCard(provider.atsError),

            if (provider.atsState == LoadingState.success &&
                provider.atsResult != null)
              _buildAtsResults(context, provider.atsResult!, lang),
          ],
        ),
      ),
    );
  }

  Widget _buildInfoBanner(String lang) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: const Color(0xFFF0F9FF),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFBAE6FD)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(Icons.info_outline, color: Color(0xFF0284C7), size: 20),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  AppStrings.of('s3_what_is_ats', lang),
                  style: const TextStyle(
                    fontWeight: FontWeight.w700,
                    color: Color(0xFF0C4A6E),
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  AppStrings.of('s3_what_is_ats_desc', lang),
                  style: const TextStyle(
                    fontSize: 12,
                    color: Color(0xFF075985),
                    height: 1.4,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildAtsResults(BuildContext context, AtsResult result, String lang) {
    final score = result.atsScore;
    final color = score >= 75
        ? const Color(0xFF16A34A)
        : score >= 50
            ? const Color(0xFFD97706)
            : const Color(0xFFDC2626);

    final label = score >= 75
        ? AppStrings.of('s3_friendly', lang)
        : score >= 50
            ? AppStrings.of('s3_needs_improvement', lang)
            : AppStrings.of('s3_high_risk', lang);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // ── Score Overview ────────────────────────────────────────
        Card(
          elevation: 1,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              children: [
                Text(
                  label,
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.w700,
                    color: color,
                  ),
                ),
                const SizedBox(height: 16),
                Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  crossAxisAlignment: CrossAxisAlignment.baseline,
                  textBaseline: TextBaseline.alphabetic,
                  children: [
                    Text(
                      '$score',
                      style: TextStyle(
                        fontSize: 48,
                        fontWeight: FontWeight.w900,
                        color: color,
                      ),
                    ),
                    Text(
                      ' / 100',
                      style: TextStyle(
                        fontSize: 20,
                        color: Colors.grey.shade500,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                LinearPercentIndicator(
                  lineHeight: 10,
                  percent: (score / 100).clamp(0.0, 1.0),
                  progressColor: color,
                  backgroundColor: const Color(0xFFF3F4F6),
                  barRadius: const Radius.circular(5),
                  animation: true,
                  animationDuration: 1000,
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),

        // ── Checklist ─────────────────────────────────────────────
        Card(
          elevation: 1,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  AppStrings.of('s3_checklist_title', lang),
                  style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                ),
                const SizedBox(height: 12),
                _checkRow(AppStrings.of('s3_email_detected', lang), result.hasEmail),
                _checkRow(AppStrings.of('s3_phone_detected', lang), result.hasPhone),
                _checkRow(AppStrings.of('s3_education_found', lang), result.hasEducation),
                _checkRow(AppStrings.of('s3_skills_found', lang), result.hasSkills),
                _checkRow(AppStrings.of('s3_projects_found', lang), result.hasProjects),
                _checkRow(AppStrings.of('s3_exp_found', lang), result.hasExperience),
                if (result.hasLinkedin) _checkRow(AppStrings.of('s3_linkedin_found', lang), true),
                if (result.hasGithub) _checkRow(AppStrings.of('s3_github_found', lang), true),
                const Divider(height: 20),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      AppStrings.of('s3_keyword_density', lang),
                      style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w500),
                    ),
                    Text(
                      '${result.keywordDensity.toStringAsFixed(1)}%',
                      style: TextStyle(
                        fontSize: 13,
                        fontWeight: FontWeight.w700,
                        color: result.keywordDensity >= 1.5 ? const Color(0xFF16A34A) : const Color(0xFFD97706),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      AppStrings.of('s3_word_count', lang),
                      style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w500),
                    ),
                    Text(
                      '${result.wordCount} ${AppStrings.of('s3_words', lang)}',
                      style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: Color(0xFF374151)),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),

        // ── Font Hygiene & Layout Diagnostic Card ─────────────────
        Card(
          elevation: 1,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.font_download_outlined, color: Color(0xFF4F46E5), size: 18),
                    const SizedBox(width: 8),
                    Text(
                      AppStrings.of('s3_font_hygiene_title', lang),
                      style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                _checkRow(AppStrings.of('s3_font_consistent', lang), result.isFontConsistent),
                _checkRow(AppStrings.of('s3_single_column', lang), !result.hasTables),
                const SizedBox(height: 8),
                if (result.fontsDetected.isNotEmpty) ...[
                  Text(
                    AppStrings.of('s3_detected_typography', lang),
                    style: const TextStyle(fontSize: 12, color: Color(0xFF6B7280)),
                  ),
                  const SizedBox(height: 4),
                  Wrap(
                    spacing: 6,
                    children: result.fontsDetected.map((f) => Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(
                        color: const Color(0xFFF3F4F6),
                        borderRadius: BorderRadius.circular(6),
                      ),
                      child: Text(f, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600)),
                    )).toList(),
                  ),
                ],
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),

        // ── LLM ATS Deep Improvements Section (Gemini ATS Copilot) ───
        if (result.aiImprovements != null)
          _buildAiImprovementsSection(result.aiImprovements!, lang),

        // ── Quick Suggestions ────────────────────────────────────────
        if (result.suggestions.isNotEmpty)
          Card(
            elevation: 1,
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.tips_and_updates_outlined, color: Color(0xFFD97706), size: 18),
                      const SizedBox(width: 8),
                      Text(
                        AppStrings.of('s3_suggestions_title', lang),
                        style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  ...result.suggestions.map((s) => Padding(
                    padding: const EdgeInsets.symmetric(vertical: 4),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text('• ', style: TextStyle(color: Color(0xFFD97706))),
                        Expanded(
                          child: Text(
                            s,
                            style: const TextStyle(fontSize: 13, color: Color(0xFF374151)),
                          ),
                        ),
                      ],
                    ),
                  )),
                ],
              ),
            ),
          ),
      ],
    );
  }

  Widget _buildAiImprovementsSection(AtsAiImprovements ai, String lang) {
    return SectionCard(
      title: AppStrings.of('s3_ai_overhaul_title', lang),
      icon: Icons.auto_awesome,
      iconColor: const Color(0xFF7C3AED),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            AppStrings.of('s3_ai_overhaul_desc', lang),
            style: const TextStyle(fontSize: 12, color: Color(0xFF6B7280)),
          ),
          const SizedBox(height: 12),

          // Executive Summary
          if (ai.executiveSummary.isNotEmpty) ...[
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: const Color(0xFFF9FAFB),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: const Color(0xFFE5E7EB)),
              ),
              child: Text(
                ai.executiveSummary,
                style: const TextStyle(fontSize: 13, color: Color(0xFF374151), height: 1.4),
              ),
            ),
            const SizedBox(height: 14),
          ],

          // Formatting Fixes
          if (ai.formattingFixes.isNotEmpty) ...[
            Text(
              AppStrings.of('s3_formatting_fixes', lang),
              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: Color(0xFF991B1B)),
            ),
            const SizedBox(height: 6),
            ...ai.formattingFixes.map((fix) => Container(
              margin: const EdgeInsets.only(bottom: 6),
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: const Color(0xFFFEF2F2),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: const Color(0xFFFECACA)),
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Icon(Icons.build_circle_outlined, size: 16, color: Color(0xFFDC2626)),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(fix, style: const TextStyle(fontSize: 12, color: Color(0xFF991B1B), height: 1.3)),
                  ),
                ],
              ),
            )),
            const SizedBox(height: 14),
          ],

          // Missing ATS Keywords
          if (ai.missingAtsKeywords.isNotEmpty) ...[
            Text(
              AppStrings.of('s3_missing_keywords', lang),
              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: Color(0xFF1E293B)),
            ),
            const SizedBox(height: 6),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: ai.missingAtsKeywords.map((kw) => Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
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

          // Bullet Transformations
          if (ai.bulletTransformations.isNotEmpty) ...[
            Text(
              AppStrings.of('s3_bullet_rewrites', lang),
              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: Color(0xFF111827)),
            ),
            const SizedBox(height: 8),
            ...ai.bulletTransformations.map((trans) => Container(
              margin: const EdgeInsets.only(bottom: 10),
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: const Color(0xFFE2E8F0)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // Before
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
                  // After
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
                  if (trans.reason.isNotEmpty) ...[
                    const SizedBox(height: 6),
                    Text(
                      '💡 ${trans.reason}',
                      style: const TextStyle(fontSize: 11, color: Color(0xFF4B5563)),
                    ),
                  ],
                ],
              ),
            )),
            const SizedBox(height: 12),
          ],

          // Action Plan
          if (ai.actionPlan.isNotEmpty) ...[
            Text(
              AppStrings.of('s3_action_plan', lang),
              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: Color(0xFF111827)),
            ),
            const SizedBox(height: 8),
            ...ai.actionPlan.asMap().entries.map((entry) => Padding(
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
                      '${entry.key + 1}',
                      style: const TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.w700),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(entry.value, style: const TextStyle(fontSize: 12, color: Color(0xFF374151), height: 1.4)),
                  ),
                ],
              ),
            )),
          ],
        ],
      ),
    );
  }

  Widget _checkRow(String label, bool passed) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Row(
        children: [
          Icon(
            passed ? Icons.check_circle : Icons.cancel,
            size: 18,
            color: passed ? const Color(0xFF16A34A) : const Color(0xFFDC2626),
          ),
          const SizedBox(width: 10),
          Text(
            label,
            style: TextStyle(
              fontSize: 13,
              color: passed ? const Color(0xFF111827) : const Color(0xFF6B7280),
              fontWeight: passed ? FontWeight.w500 : FontWeight.w400,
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
            child: Text(error, style: const TextStyle(color: Color(0xFF991B1B))),
          ),
        ],
      ),
    );
  }
}
