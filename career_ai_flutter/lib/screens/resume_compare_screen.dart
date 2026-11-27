// lib/screens/resume_compare_screen.dart
// Screen 5: Multi-Resume & Peer Comparison (2–3 Resumes) with Gemini LLM Copilot & Individual Slot Picking

import 'package:flutter/material.dart';
import 'package:file_picker/file_picker.dart';
import 'package:provider/provider.dart';
import 'package:percent_indicator/circular_percent_indicator.dart';
import '../providers/analysis_provider.dart';
import '../models/analysis_result.dart';
import '../widgets/section_card.dart';
import '../widgets/global_app_bar_actions.dart';
import '../utils/app_strings.dart';

class ResumeCompareScreen extends StatelessWidget {
  const ResumeCompareScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<AnalysisProvider>();
    final lang = provider.selectedLanguage;

    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: AppBar(
        title: Text(AppStrings.of('s5_compare_title', lang)),
        actions: const [
          GlobalAppBarActions(),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _buildHeader(
              AppStrings.of('s5_header_title', lang),
              AppStrings.of('s5_header_subtitle', lang),
            ),
            const SizedBox(height: 20),

            // Step 1: Upload Multiple Resumes via 3 dedicated slots
            _buildStepHeader(
              AppStrings.of('s1_step1_badge', lang),
              AppStrings.of('s4_upload_multiple', lang),
              '👥',
            ),
            const SizedBox(height: 10),
            _buildSlotsUploadSection(context, provider, lang),
            const SizedBox(height: 20),

            // Step 2: Target Role
            _buildStepHeader(
              AppStrings.of('s1_step2_badge', lang),
              AppStrings.of('s5_select_role', lang),
              '💼',
            ),
            const SizedBox(height: 10),
            _buildRoleDropdown(context, provider),
            const SizedBox(height: 24),

            // Compare Button
            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                style: ElevatedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(vertical: 14),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                  backgroundColor: const Color(0xFF4F46E5),
                  foregroundColor: Colors.white,
                ),
                icon: provider.compareState == LoadingState.loading
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2),
                      )
                    : const Icon(Icons.compare_arrows),
                label: Text(
                  provider.compareState == LoadingState.loading
                      ? AppStrings.of('s5_btn_comparing', lang)
                      : AppStrings.of('s5_btn_compare', lang),
                  style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                ),
                onPressed: provider.compareState == LoadingState.loading || provider.compareFiles.length < 2
                    ? null
                    : () => provider.compareResumes(),
              ),
            ),
            if (provider.compareFiles.length < 2) ...[
              const SizedBox(height: 8),
              Center(
                child: Text(
                  lang == 'hi'
                      ? '⚠️ तुलना शुरू करने के लिए कृपया कम से कम 2 बायोडाटा अपलोड करें।'
                      : '⚠️ Please upload at least 2 resumes to enable head-to-head comparison.',
                  style: const TextStyle(fontSize: 12, color: Color(0xFFDC2626), fontWeight: FontWeight.w500),
                ),
              ),
            ],
            const SizedBox(height: 24),

            // Error
            if (provider.compareState == LoadingState.error)
              _buildErrorCard(provider.compareError),

            // Results
            if (provider.compareState == LoadingState.success && provider.compareResult != null) ...[
              _buildResults(context, provider.compareResult!, lang),
            ],
          ],
        ),
      ),
    );
  }

  // ── Header Widget ──────────────────────────────────────────────
  Widget _buildHeader(String title, String subtitle) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFFEEF2FF),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFC7D2FE)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.psychology, color: Color(0xFF4F46E5), size: 22),
              const SizedBox(width: 8),
              Text(
                title,
                style: const TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w700,
                  color: Color(0xFF312E81),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            subtitle,
            style: const TextStyle(fontSize: 12, color: Color(0xFF4B5563), height: 1.4),
          ),
        ],
      ),
    );
  }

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
            fontSize: 15,
            fontWeight: FontWeight.w700,
            color: Color(0xFF111827),
          ),
        ),
      ],
    );
  }

  // ── 3-Slot Resume Upload Section (Foolproof on Web & Native) ────
  Widget _buildSlotsUploadSection(BuildContext context, AnalysisProvider provider, String lang) {
    return Column(
      children: [
        _buildSlotCard(
          context: context,
          provider: provider,
          slotIndex: 0,
          title: AppStrings.of('s5_slot1_title', lang),
          file: provider.compareSlot1,
          icon: Icons.person,
          color: const Color(0xFF4F46E5),
          lang: lang,
          isRequired: true,
        ),
        const SizedBox(height: 10),
        _buildSlotCard(
          context: context,
          provider: provider,
          slotIndex: 1,
          title: AppStrings.of('s5_slot2_title', lang),
          file: provider.compareSlot2,
          icon: Icons.people_outline,
          color: const Color(0xFF0891B2),
          lang: lang,
          isRequired: true,
        ),
        const SizedBox(height: 10),
        _buildSlotCard(
          context: context,
          provider: provider,
          slotIndex: 2,
          title: AppStrings.of('s5_slot3_title', lang),
          file: provider.compareSlot3,
          icon: Icons.person_add_alt_1_outlined,
          color: const Color(0xFF7C3AED),
          lang: lang,
          isRequired: false,
        ),
        const SizedBox(height: 10),

        // Quick Batch Picker
        InkWell(
          onTap: () async {
            final result = await FilePicker.platform.pickFiles(
              type: FileType.custom,
              allowedExtensions: ['pdf', 'docx', 'doc'],
              allowMultiple: true,
              withData: true,
            );
            if (result != null && result.files.isNotEmpty) {
              provider.setCompareFiles(result.files);
            }
          },
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 6),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Icon(Icons.file_copy_outlined, size: 16, color: Color(0xFF6B7280)),
                const SizedBox(width: 6),
                Text(
                  AppStrings.of('s5_multi_upload_hint', lang),
                  style: const TextStyle(fontSize: 12, color: Color(0xFF4F46E5), fontWeight: FontWeight.w600, decoration: TextDecoration.underline),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildSlotCard({
    required BuildContext context,
    required AnalysisProvider provider,
    required int slotIndex,
    required String title,
    required PlatformFile? file,
    required IconData icon,
    required Color color,
    required String lang,
    required bool isRequired,
  }) {
    final hasFile = file != null;

    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: hasFile ? color.withAlpha(120) : const Color(0xFFE2E8F0),
          width: hasFile ? 1.5 : 1,
        ),
        boxShadow: [
          BoxShadow(color: Colors.black.withAlpha(6), blurRadius: 4, offset: const Offset(0, 1)),
        ],
      ),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: color.withAlpha(20),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(icon, color: color, size: 22),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Text(
                      title,
                      style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: Color(0xFF1E293B)),
                    ),
                    if (isRequired)
                      const Text(' *', style: TextStyle(color: Color(0xFFDC2626), fontWeight: FontWeight.bold)),
                  ],
                ),
                const SizedBox(height: 3),
                if (hasFile)
                  Row(
                    children: [
                      const Icon(Icons.check_circle, size: 14, color: Color(0xFF16A34A)),
                      const SizedBox(width: 4),
                      Expanded(
                        child: Text(
                          file.name,
                          style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: Color(0xFF166534)),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    ],
                  )
                else
                  Text(
                    AppStrings.of('s5_slot_hint', lang),
                    style: const TextStyle(fontSize: 11, color: Color(0xFF94A3B8)),
                  ),
              ],
            ),
          ),
          const SizedBox(width: 8),
          if (hasFile) ...[
            OutlinedButton(
              style: OutlinedButton.styleFrom(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                minimumSize: Size.zero,
                tapTargetSize: MaterialTapTargetSize.shrinkWrap,
              ),
              onPressed: () async {
                final result = await FilePicker.platform.pickFiles(
                  type: FileType.custom,
                  allowedExtensions: ['pdf', 'docx', 'doc'],
                  withData: true,
                );
                if (result != null && result.files.isNotEmpty) {
                  provider.setCompareSlot(slotIndex, result.files.first);
                }
              },
              child: Text(AppStrings.of('s5_slot_change', lang), style: const TextStyle(fontSize: 11)),
            ),
            IconButton(
              icon: const Icon(Icons.close, size: 18, color: Color(0xFF94A3B8)),
              onPressed: () => provider.setCompareSlot(slotIndex, null),
              tooltip: AppStrings.of('s5_slot_remove', lang),
            ),
          ] else
            ElevatedButton.icon(
              style: ElevatedButton.styleFrom(
                backgroundColor: color,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                minimumSize: Size.zero,
                tapTargetSize: MaterialTapTargetSize.shrinkWrap,
              ),
              icon: const Icon(Icons.upload_file, size: 14),
              label: Text(
                lang == 'hi' ? 'अपलोड करें' : 'Upload',
                style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold),
              ),
              onPressed: () async {
                final result = await FilePicker.platform.pickFiles(
                  type: FileType.custom,
                  allowedExtensions: ['pdf', 'docx', 'doc'],
                  withData: true,
                );
                if (result != null && result.files.isNotEmpty) {
                  provider.setCompareSlot(slotIndex, result.files.first);
                }
              },
            ),
        ],
      ),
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
          BoxShadow(color: Colors.black.withAlpha(10), blurRadius: 8, offset: const Offset(0, 2)),
        ],
      ),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<String>(
          value: provider.selectedRole.isNotEmpty ? provider.selectedRole : provider.roles.first,
          isExpanded: true,
          icon: const Icon(Icons.keyboard_arrow_down),
          borderRadius: BorderRadius.circular(12),
          items: provider.roles.map((role) => DropdownMenuItem(
            value: role,
            child: Text(role, style: const TextStyle(fontSize: 14)),
          )).toList(),
          onChanged: (val) {
            if (val != null) provider.setSelectedRole(val);
          },
        ),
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
          Expanded(child: Text(error, style: const TextStyle(color: Color(0xFF991B1B)))),
        ],
      ),
    );
  }

  // ── Comparison Results Rendering ──────────────────────────────
  Widget _buildResults(BuildContext context, MultiResumeCompareResult res, String lang) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // 1. Winner Banner Card
        Container(
          width: double.infinity,
          padding: const EdgeInsets.all(18),
          decoration: BoxDecoration(
            gradient: const LinearGradient(
              colors: [Color(0xFF1E1B4B), Color(0xFF312E81), Color(0xFF4338CA)],
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
            ),
            borderRadius: BorderRadius.circular(16),
            boxShadow: [
              BoxShadow(color: const Color(0xFF4F46E5).withAlpha(50), blurRadius: 14, offset: const Offset(0, 4)),
            ],
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: const Color(0xFFFBBF24).withAlpha(40),
                      shape: BoxShape.circle,
                    ),
                    child: const Icon(Icons.emoji_events, color: Color(0xFFFCD34D), size: 28),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          AppStrings.of('s5_winner_badge', lang),
                          style: const TextStyle(
                            color: Color(0xFFFCD34D),
                            fontSize: 11,
                            fontWeight: FontWeight.w800,
                            letterSpacing: 1.2,
                          ),
                        ),
                        Text(
                          res.winnerName,
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 20,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                decoration: BoxDecoration(
                  color: Colors.white.withAlpha(25),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  res.verdictHeadline,
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Text(
                res.detailedComparison,
                style: TextStyle(
                  color: Colors.white.withAlpha(220),
                  fontSize: 13,
                  height: 1.5,
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 20),

        // 2. Head-to-Head Candidate Rankings
        SectionCard(
          title: AppStrings.of('s5_rankings_title', lang),
          icon: Icons.format_list_numbered,
          iconColor: const Color(0xFF4F46E5),
          child: Column(
            children: res.candidateRankings.map((c) => _buildCandidateRankingCard(c, lang)).toList(),
          ),
        ),
        const SizedBox(height: 16),

        // 3. Key Takeaways
        if (res.headToHeadTakeaways.isNotEmpty)
          SectionCard(
            title: AppStrings.of('s5_takeaways_title', lang),
            icon: Icons.lightbulb_outline,
            iconColor: const Color(0xFFD97706),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: res.headToHeadTakeaways.map((takeaway) => Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Icon(Icons.arrow_right, color: Color(0xFFD97706), size: 20),
                    const SizedBox(width: 4),
                    Expanded(
                      child: Text(
                        takeaway,
                        style: const TextStyle(fontSize: 13, color: Color(0xFF374151), height: 1.4),
                      ),
                    ),
                  ],
                ),
              )).toList(),
            ),
          ),
      ],
    );
  }

  Widget _buildCandidateRankingCard(CandidateRanking candidate, String lang) {
    final isRank1 = candidate.rank == 1;
    final score = candidate.fitScore / 100.0;

    return Container(
      margin: const EdgeInsets.only(bottom: 14),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: isRank1 ? const Color(0xFFF0FDF4) : Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: isRank1 ? const Color(0xFF86EFAC) : const Color(0xFFE5E7EB),
          width: isRank1 ? 1.5 : 1,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 32,
                height: 32,
                decoration: BoxDecoration(
                  color: isRank1 ? const Color(0xFF16A34A) : const Color(0xFF6B7280),
                  shape: BoxShape.circle,
                ),
                alignment: Alignment.center,
                child: Text(
                  '#${candidate.rank}',
                  style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w800, fontSize: 13),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      candidate.name,
                      style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
                    ),
                    Text(
                      'ATS: ${candidate.atsScore}/100',
                      style: const TextStyle(fontSize: 11, color: Color(0xFF6B7280)),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ],
                ),
              ),
              CircularPercentIndicator(
                radius: 26,
                lineWidth: 5,
                percent: score.clamp(0.0, 1.0),
                center: Text(
                  '${candidate.fitScore.toStringAsFixed(0)}%',
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w800,
                    color: isRank1 ? const Color(0xFF16A34A) : const Color(0xFF374151),
                  ),
                ),
                progressColor: isRank1 ? const Color(0xFF16A34A) : const Color(0xFF4F46E5),
                backgroundColor: const Color(0xFFE5E7EB),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Text(
            candidate.whyThisRank,
            style: const TextStyle(fontSize: 12, color: Color(0xFF4B5563), height: 1.4),
          ),
          const SizedBox(height: 10),

          // Advantage
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: const Color(0xFFDCFCE7),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Icon(Icons.thumb_up, color: Color(0xFF16A34A), size: 14),
                const SizedBox(width: 6),
                Expanded(
                  child: RichText(
                    text: TextSpan(
                      children: [
                        TextSpan(
                          text: AppStrings.of('s5_advantage', lang),
                          style: const TextStyle(fontWeight: FontWeight.w700, color: Color(0xFF166534), fontSize: 12),
                        ),
                        TextSpan(
                          text: candidate.biggestAdvantage,
                          style: const TextStyle(color: Color(0xFF166534), fontSize: 12),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 6),

          // Must Fix
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: const Color(0xFFFEE2E2),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Icon(Icons.build, color: Color(0xFFDC2626), size: 14),
                const SizedBox(width: 6),
                Expanded(
                  child: RichText(
                    text: TextSpan(
                      children: [
                        TextSpan(
                          text: AppStrings.of('s5_must_fix', lang),
                          style: const TextStyle(fontWeight: FontWeight.w700, color: Color(0xFF991B1B), fontSize: 12),
                        ),
                        TextSpan(
                          text: candidate.mustFix,
                          style: const TextStyle(color: Color(0xFF991B1B), fontSize: 12),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
