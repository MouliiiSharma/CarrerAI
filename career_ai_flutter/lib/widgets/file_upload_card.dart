// lib/widgets/file_upload_card.dart
// Reusable file picker card for both single (student) and multiple (recruiter) uploads.
// Compatible with Flutter Web, Windows, Android, and iOS using withData: true.

import 'package:flutter/material.dart';
import 'package:file_picker/file_picker.dart';

class FileUploadCard extends StatelessWidget {
  final String? fileName;
  final VoidCallback? onFilePicked;
  final Function(PlatformFile file)? onSingleFilePicked;
  final Function(List<PlatformFile> files)? onMultipleFilesPicked;
  final bool allowMultiple;
  final String hint;

  const FileUploadCard({
    super.key,
    this.fileName,
    this.onFilePicked,
    this.onSingleFilePicked,
    this.onMultipleFilesPicked,
    this.allowMultiple = false,
    this.hint = 'Upload your resume (PDF or DOCX)',
  });

  Future<void> _pickFile(BuildContext context) async {
    final result = await FilePicker.platform.pickFiles(
      type: FileType.custom,
      allowedExtensions: ['pdf', 'docx', 'doc'],
      allowMultiple: allowMultiple,
      withData: true, // Crucial: loads bytes into memory for Web & Desktop!
    );

    if (result == null) return;

    if (allowMultiple && onMultipleFilesPicked != null) {
      final validFiles = result.files
          .where((f) => f.bytes != null || f.path != null)
          .toList();
      onMultipleFilesPicked!(validFiles);
    } else if (!allowMultiple &&
        onSingleFilePicked != null &&
        result.files.isNotEmpty) {
      onSingleFilePicked!(result.files.first);
    }
  }

  @override
  Widget build(BuildContext context) {
    final bool hasFile = fileName != null && fileName!.isNotEmpty;

    return GestureDetector(
      onTap: () => _pickFile(context),
      child: Container(
        width: double.infinity,
        padding: const EdgeInsets.all(24),
        decoration: BoxDecoration(
          color: hasFile
              ? const Color(0xFFEEF2FF)
              : const Color(0xFFF9FAFB),
          borderRadius: BorderRadius.circular(16),
          border: Border.all(
            color: hasFile
                ? const Color(0xFF6366F1)
                : const Color(0xFFD1D5DB),
            width: hasFile ? 2 : 1.5,
            style: BorderStyle.solid,
          ),
        ),
        child: Column(
          children: [
            Icon(
              hasFile ? Icons.description_rounded : Icons.cloud_upload_outlined,
              size: 40,
              color: hasFile
                  ? const Color(0xFF4F46E5)
                  : const Color(0xFF9CA3AF),
            ),
            const SizedBox(height: 10),
            Text(
              hasFile ? fileName! : hint,
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 14,
                fontWeight:
                    hasFile ? FontWeight.w600 : FontWeight.w400,
                color: hasFile
                    ? const Color(0xFF4F46E5)
                    : const Color(0xFF6B7280),
              ),
            ),
            const SizedBox(height: 6),
            Text(
              hasFile ? 'Tap to change file' : 'Tap to browse • PDF or DOCX',
              style: const TextStyle(
                fontSize: 12,
                color: Color(0xFF9CA3AF),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
