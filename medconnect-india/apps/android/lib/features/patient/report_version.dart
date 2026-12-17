import '../../core/api_client.dart';

bool mayOpenReport(JsonMap row) =>
    (row['status'] == null ||
        const {'FINAL', 'AMENDED'}.contains(row['status'])) &&
    (row['lifecycle'] == null ||
        const {'CURRENT', 'SUPERSEDED'}.contains(row['lifecycle']));

String versionLabel(JsonMap row) => switch (row['lifecycle']) {
  'WITHDRAWN' => 'Withdrawn. Contact the laboratory.',
  'ON_HOLD' => 'On hold. Contact the laboratory.',
  'SUPERSEDED' => 'Superseded. See the latest report.',
  'CURRENT' when row['version'] is int && (row['version'] as int) > 1 =>
    'Corrected report · Current',
  'CURRENT' => 'Current report',
  _ => mayOpenReport(row) ? 'Issued report' : 'Report unavailable',
};

String versionNotice(JsonMap row, String Function(String) translate) => [
  if (row['version'] is int) "${translate('Version')} ${row['version']}",
  translate(versionLabel(row)),
].join(' · ');
