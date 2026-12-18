import 'dart:async';

class GithubRepoItem {
  final String name;
  final String description;
  final String language;
  final int stars;
  final int openIssues;
  final String latestCommit;

  GithubRepoItem({
    required this.name,
    required this.description,
    required this.language,
    required this.stars,
    required this.openIssues,
    required this.latestCommit,
  });
}

class GithubService {
  static final GithubService _instance = GithubService._internal();
  factory GithubService() => _instance;
  GithubService._internal();

  final List<GithubRepoItem> _mockRepos = [
    GithubRepoItem(
      name: 'UGI_AI',
      description: 'Advanced Jarvis-style Autonomous AI Assistant for Windows & Android.',
      language: 'Python / Dart',
      stars: 128,
      openIssues: 3,
      latestCommit: 'feat: Add ERA-inspired multi-agent architecture and neural voice',
    ),
    GithubRepoItem(
      name: 'ugi_mobile_flutter',
      description: 'Native Flutter client with holographic orb and offline memory vault.',
      language: 'Dart',
      stars: 45,
      openIssues: 0,
      latestCommit: 'init: Implement 8-specialist agent core and device telemetry',
    ),
  ];

  List<GithubRepoItem> get repositories => List.unmodifiable(_mockRepos);

  Future<List<GithubRepoItem>> fetchRepositories() async {
    await Future.delayed(const Duration(milliseconds: 300));
    return _mockRepos;
  }
}
