// lib/screens/recruiter_screen.dart
// Screen 4: Recruiter Mode — Upload multiple resumes + Benchmark Role OR Custom JD → Ranked leaderboard

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:file_picker/file_picker.dart';
import 'package:provider/provider.dart';
import '../providers/analysis_provider.dart';
import '../models/analysis_result.dart';
import '../widgets/global_app_bar_actions.dart';
import '../utils/app_strings.dart';

class RecruiterScreen extends StatefulWidget {
  const RecruiterScreen({super.key});

  @override
  State<RecruiterScreen> createState() => _RecruiterScreenState();
}

class _RecruiterScreenState extends State<RecruiterScreen> {
  bool _useCustomJd = false;
  final TextEditingController _jdController = TextEditingController();

  @override
  void dispose() {
    _jdController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final lang = context.watch<AnalysisProvider>().selectedLanguage;

    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: AppBar(
        title: Text(AppStrings.of('s4_recruiter_title', lang)),
        actions: const [
          GlobalAppBarActions(),
        ],
      ),
      body: Consumer<AnalysisProvider>(
        builder: (context, provider, _) {
          return SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // ── Info Card ─────────────────────────────────────
                _buildInfoCard(),
                const SizedBox(height: 16),

                // ── Role Type Toggle (Benchmark vs Custom JD) ──────
                _buildModeToggle(),
                const SizedBox(height: 14),

                if (!_useCustomJd)
                  _buildRoleSelector(context, provider)
                else
                  _buildCustomJdInput(),
                const SizedBox(height: 16),

                // ── Multi-file Upload ─────────────────────────────
                _buildMultiFileUpload(context, provider),
                const SizedBox(height: 16),

                // ── Rank Button ───────────────────────────────────
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    icon: provider.recruiterState == LoadingState.loading
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(
                              color: Colors.white,
                              strokeWidth: 2,
                            ),
                          )
                        : const Icon(Icons.leaderboard_outlined),
                    label: Text(
                      provider.recruiterState == LoadingState.loading
                          ? 'Evaluating & Ranking Candidates...'
                          : (_useCustomJd ? 'Rank Against Custom JD' : 'Rank All Candidates'),
                    ),
                    onPressed: provider.recruiterState == LoadingState.loading ||
                            provider.recruiterFiles.isEmpty ||
                            (_useCustomJd && _jdController.text.trim().isEmpty)
                        ? null
                        : () {
                            if (_useCustomJd) {
                              provider.batchRankCustomJd(_jdController.text);
                            } else {
                              provider.batchRankResumes();
                            }
                          },
                  ),
                ),
                const SizedBox(height: 20),

                // ── Error ─────────────────────────────────────────
                if (provider.recruiterState == LoadingState.error)
                  _buildErrorCard(provider.recruiterError),

                // ── Leaderboard ───────────────────────────────────
                if (provider.recruiterState == LoadingState.success &&
                    provider.recruiterCandidates.isNotEmpty)
                  _buildLeaderboard(context, provider, provider.recruiterCandidates),
              ],
            ),
          );
        },
      ),
    );
  }

  Widget _buildModeToggle() {
    return Container(
      decoration: BoxDecoration(
        color: const Color(0xFFF3F4F6),
        borderRadius: BorderRadius.circular(10),
      ),
      padding: const EdgeInsets.all(4),
      child: Row(
        children: [
          Expanded(
            child: GestureDetector(
              onTap: () => setState(() => _useCustomJd = false),
              child: Container(
                padding: const EdgeInsets.symmetric(vertical: 8),
                decoration: BoxDecoration(
                  color: !_useCustomJd ? Colors.white : Colors.transparent,
                  borderRadius: BorderRadius.circular(8),
                  boxShadow: !_useCustomJd
                      ? [BoxShadow(color: Colors.black.withOpacity(0.05), blurRadius: 4)]
                      : null,
                ),
                child: Center(
                  child: Text(
                    'Benchmark Roles (22)',
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: !_useCustomJd ? FontWeight.w700 : FontWeight.w500,
                      color: !_useCustomJd ? const Color(0xFF4F46E5) : const Color(0xFF6B7280),
                    ),
                  ),
                ),
              ),
            ),
          ),
          Expanded(
            child: GestureDetector(
              onTap: () => setState(() => _useCustomJd = true),
              child: Container(
                padding: const EdgeInsets.symmetric(vertical: 8),
                decoration: BoxDecoration(
                  color: _useCustomJd ? Colors.white : Colors.transparent,
                  borderRadius: BorderRadius.circular(8),
                  boxShadow: _useCustomJd
                      ? [BoxShadow(color: Colors.black.withOpacity(0.05), blurRadius: 4)]
                      : null,
                ),
                child: Center(
                  child: Text(
                    'Custom JD (Paste Text)',
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: _useCustomJd ? FontWeight.w700 : FontWeight.w500,
                      color: _useCustomJd ? const Color(0xFF4F46E5) : const Color(0xFF6B7280),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildCustomJdInput() {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Paste Job Description (JD):',
              style: TextStyle(fontWeight: FontWeight.w700, fontSize: 14),
            ),
            const SizedBox(height: 6),
            const Text(
              'spaCy NER will automatically extract required skills and experience from your text.',
              style: TextStyle(fontSize: 12, color: Color(0xFF6B7280)),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: _jdController,
              maxLines: 5,
              decoration: InputDecoration(
                hintText: 'e.g. Seeking Senior AI Engineer with Python, PyTorch, Docker, MLOps, and 3+ years experience...',
                hintStyle: const TextStyle(fontSize: 12, color: Color(0xFF9CA3AF)),
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
                contentPadding: const EdgeInsets.all(12),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildInfoCard() {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [Color(0xFF4F46E5), Color(0xFF7C3AED)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(14),
      ),
      child: Row(
        children: [
          const Icon(Icons.groups_outlined, color: Colors.white, size: 32),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: const [
                Text(
                  'Recruiter Portal & Ranking',
                  style: TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.w700,
                    fontSize: 16,
                  ),
                ),
                SizedBox(height: 4),
                Text(
                  'Upload resumes in batch and rank candidates against benchmark roles or your custom JD.',
                  style: TextStyle(
                    color: Colors.white70,
                    fontSize: 12,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildRoleSelector(BuildContext context, AnalysisProvider provider) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Hiring For:',
              style: TextStyle(fontWeight: FontWeight.w700, fontSize: 14),
            ),
            const SizedBox(height: 10),
            if (provider.roles.isEmpty)
              const LinearProgressIndicator()
            else
              DropdownButtonHideUnderline(
                child: DropdownButton<String>(
                  value: provider.selectedRole.isNotEmpty
                      ? provider.selectedRole
                      : null,
                  isExpanded: true,
                  hint: const Text('Select role you are hiring for'),
                  borderRadius: BorderRadius.circular(12),
                  items: provider.roles
                      .map((r) => DropdownMenuItem(
                          value: r,
                          child: Text(r,
                              style: const TextStyle(fontSize: 14))))
                      .toList(),
                  onChanged: (v) {
                    if (v != null) provider.setSelectedRole(v);
                  },
                ),
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildMultiFileUpload(
      BuildContext context, AnalysisProvider provider) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const Text(
                  'Candidate Resumes',
                  style: TextStyle(
                    fontWeight: FontWeight.w700,
                    fontSize: 14,
                  ),
                ),
                TextButton.icon(
                  icon: const Icon(Icons.add),
                  label: const Text('Add Files'),
                  onPressed: () async {
                    final result = await FilePicker.platform.pickFiles(
                      type: FileType.custom,
                      allowedExtensions: ['pdf', 'docx', 'doc', 'png', 'jpg'],
                      allowMultiple: true,
                      withData: true,
                    );
                    if (result != null) {
                      final validFiles = result.files
                          .where((f) => f.bytes != null || f.path != null)
                          .toList();
                      provider.setRecruiterFiles(validFiles);
                    }
                  },
                ),
              ],
            ),
            const SizedBox(height: 10),
            if (provider.recruiterFileNames.isEmpty)
              Container(
                padding: const EdgeInsets.symmetric(vertical: 24),
                width: double.infinity,
                decoration: BoxDecoration(
                  color: const Color(0xFFF9FAFB),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(
                    color: const Color(0xFFD1D5DB),
                    style: BorderStyle.solid,
                  ),
                ),
                child: const Column(
                  children: [
                    Icon(Icons.upload_file_outlined,
                        size: 36, color: Color(0xFF9CA3AF)),
                    SizedBox(height: 8),
                    Text(
                      'No resumes added yet.\nTap "Add Files" to upload candidate resumes.',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        color: Color(0xFF9CA3AF),
                        fontSize: 13,
                      ),
                    ),
                  ],
                ),
              )
            else
              ListView.separated(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: provider.recruiterFileNames.length,
                separatorBuilder: (_, __) =>
                    const Divider(height: 1),
                itemBuilder: (_, index) {
                  final name = provider.recruiterFileNames[index];
                  return ListTile(
                    contentPadding:
                        const EdgeInsets.symmetric(horizontal: 4),
                    leading: const Icon(Icons.picture_as_pdf_outlined,
                        color: Color(0xFF4F46E5)),
                    title: Text(
                      name,
                      style: const TextStyle(fontSize: 13),
                    ),
                    trailing: const Icon(Icons.check_circle,
                        size: 16, color: Color(0xFF16A34A)),
                  );
                },
              ),
            if (provider.recruiterFileNames.isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(
                  '${provider.recruiterFileNames.length} resume(s) selected',
                  style: const TextStyle(
                    color: Color(0xFF4F46E5),
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildLeaderboard(BuildContext context, AnalysisProvider provider, List<RecruiterCandidate> candidates) {
    final shortlisted =
        candidates.where((c) => c.recommendation == 'Yes').toList();
    final rejected =
        candidates.where((c) => c.recommendation != 'Yes').toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // ── Summary Row ───────────────────────────────────────────
        Row(
          children: [
            Expanded(
              child: _summaryTile(
                '${shortlisted.length}',
                'Shortlisted',
                const Color(0xFF16A34A),
                const Color(0xFFDCFCE7),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: _summaryTile(
                '${rejected.length}',
                'Rejected',
                const Color(0xFFDC2626),
                const Color(0xFFFEE2E2),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: _summaryTile(
                '${candidates.length}',
                'Total',
                const Color(0xFF4F46E5),
                const Color(0xFFEEF2FF),
              ),
            ),
          ],
        ),
        const SizedBox(height: 16),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            const Text(
              'Ranked Leaderboard',
              style: TextStyle(
                fontWeight: FontWeight.w700,
                fontSize: 16,
              ),
            ),
            if (provider.recruiterExportCsv.isNotEmpty)
              OutlinedButton.icon(
                icon: const Icon(Icons.download, size: 16),
                label: const Text('Export CSV', style: TextStyle(fontSize: 12)),
                onPressed: () {
                  Clipboard.setData(ClipboardData(text: provider.recruiterExportCsv));
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('CSV copied to clipboard! Paste into Excel to save.')),
                  );
                },
              ),
          ],
        ),
        const SizedBox(height: 10),
        ...candidates
            .map((candidate) => _buildCandidateCard(candidate))
            .toList(),
      ],
    );
  }

  Widget _summaryTile(
      String count, String label, Color textColor, Color bgColor) {
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 14),
      decoration: BoxDecoration(
        color: bgColor,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        children: [
          Text(
            count,
            style: TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.w800,
              color: textColor,
            ),
          ),
          Text(
            label,
            style: TextStyle(
              fontSize: 12,
              color: textColor.withOpacity(0.8),
              fontWeight: FontWeight.w500,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildCandidateCard(RecruiterCandidate candidate) {
    final isShortlisted = candidate.recommendation == 'Yes';
    final scoreColor = candidate.fitScore >= 75
        ? const Color(0xFF16A34A)
        : candidate.fitScore >= 60
            ? const Color(0xFFD97706)
            : const Color(0xFFDC2626);

    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // ── Rank Badge ────────────────────────────────────────
            Container(
              width: 36,
              height: 36,
              decoration: BoxDecoration(
                color: candidate.rank == 1
                    ? const Color(0xFFFEF3C7)
                    : candidate.rank == 2
                        ? const Color(0xFFF3F4F6)
                        : const Color(0xFFFEF2F2),
                shape: BoxShape.circle,
              ),
              child: Center(
                child: Text(
                  '#${candidate.rank}',
                  style: TextStyle(
                    fontWeight: FontWeight.w700,
                    fontSize: 12,
                    color: candidate.rank == 1
                        ? const Color(0xFFD97706)
                        : candidate.rank == 2
                            ? const Color(0xFF6B7280)
                            : const Color(0xFFDC2626),
                  ),
                ),
              ),
            ),
            const SizedBox(width: 12),

            // ── Candidate Info ────────────────────────────────────
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment:
                        MainAxisAlignment.spaceBetween,
                    children: [
                      Expanded(
                        child: Text(
                          candidate.candidateName,
                          style: const TextStyle(
                            fontWeight: FontWeight.w700,
                            fontSize: 15,
                          ),
                        ),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(
                            horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(
                          color: isShortlisted
                              ? const Color(0xFFDCFCE7)
                              : const Color(0xFFFEE2E2),
                          borderRadius: BorderRadius.circular(20),
                        ),
                        child: Text(
                          isShortlisted ? '✅ Shortlisted' : '❌ Rejected',
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                            color: isShortlisted
                                ? const Color(0xFF16A34A)
                                : const Color(0xFF991B1B),
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      const Text(
                        'Weighted Score: ',
                        style: TextStyle(fontSize: 12, color: Color(0xFF6B7280)),
                      ),
                      Text(
                        '${candidate.fitScore.toStringAsFixed(1)}%',
                        style: TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w700,
                          color: scoreColor,
                        ),
                      ),
                      const SizedBox(width: 12),
                      const Text(
                        'XGBoost ML: ',
                        style: TextStyle(fontSize: 12, color: Color(0xFF6B7280)),
                      ),
                      Text(
                        '${candidate.mlFitProbability.toStringAsFixed(1)}%',
                        style: const TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w700,
                          color: Color(0xFF6D28D9),
                        ),
                      ),
                    ],
                  ),
                  if (candidate.topShapAdvantage.isNotEmpty) ...[
                    const SizedBox(height: 4),
                    Row(
                      children: [
                        const Icon(Icons.star_outline, size: 13, color: Color(0xFFD97706)),
                        const SizedBox(width: 4),
                        Text(
                          'SHAP Key Advantage: ${candidate.topShapAdvantage}',
                          style: const TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                            color: Color(0xFFB45309),
                          ),
                        ),
                      ],
                    ),
                  ],
                  if (candidate.missingRequired.isNotEmpty) ...[
                    const SizedBox(height: 6),
                    Text(
                      'Missing: ${candidate.missingRequired.take(3).join(", ")}${candidate.missingRequired.length > 3 ? " +${candidate.missingRequired.length - 3} more" : ""}',
                      style: const TextStyle(
                        fontSize: 12,
                        color: Color(0xFF9CA3AF),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildErrorCard(String error) {
    return Container(
      margin: const EdgeInsets.only(bottom: 16),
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
}
