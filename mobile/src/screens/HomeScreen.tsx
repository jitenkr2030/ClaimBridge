import React from 'react';
import { View, StyleSheet, ScrollView, RefreshControl } from 'react-native';
import { Card, Title, Paragraph, Button, Text } from 'react-native-paper';
import { useQuery } from '@tanstack/react-query';
import api from '../api/client';
import { useNavigation } from '@react-navigation/native';

export default function HomeScreen() {
  const navigation = useNavigation<any>();
  const { data: stats, refetch, isLoading } = useQuery({
    queryKey: ['caseStats'],
    queryFn: () => api.caseStats().then(r => r.data),
  });

  const { data: casesData } = useQuery({
    queryKey: ['recentCases'],
    queryFn: () => api.listCases().then(r => r.data),
  });

  return (
    <ScrollView
      style={styles.container}
      refreshControl={<RefreshControl refreshing={isLoading} onRefresh={refetch} />}
    >
      <Card style={styles.heroCard}>
        <Card.Content>
          <Title style={styles.heroTitle}>Welcome to ClaimBridge</Title>
          <Paragraph style={styles.heroSubtitle}>Don't fight your claims alone.</Paragraph>
          <Button
            mode="contained"
            onPress={() => navigation.navigate('Cases', { screen: 'NewCase' })}
            style={styles.ctaButton}
          >
            Submit New Case
          </Button>
        </Card.Content>
      </Card>

      <View style={styles.statsRow}>
        <Card style={styles.statCard}>
          <Card.Content>
            <Text style={styles.statValue}>{stats?.total ?? '—'}</Text>
            <Text style={styles.statLabel}>Total</Text>
          </Card.Content>
        </Card>
        <Card style={styles.statCard}>
          <Card.Content>
            <Text style={[styles.statValue, { color: '#FD7E14' }]}>{stats?.open ?? '—'}</Text>
            <Text style={styles.statLabel}>In Progress</Text>
          </Card.Content>
        </Card>
        <Card style={styles.statCard}>
          <Card.Content>
            <Text style={[styles.statValue, { color: '#198754' }]}>{stats?.resolved ?? '—'}</Text>
            <Text style={styles.statLabel}>Resolved</Text>
          </Card.Content>
        </Card>
      </View>

      <Title style={styles.sectionTitle}>Recent Cases</Title>
      {(casesData?.results || []).slice(0, 3).map((c: any) => (
        <Card key={c.id} style={styles.caseCard} onPress={() => navigation.navigate('Cases', { screen: 'CaseDetail', params: { id: c.id } })}>
          <Card.Content>
            <Text style={styles.caseId}>{c.case_id}</Text>
            <Text style={styles.caseTitle}>{c.title}</Text>
            <View style={styles.caseMeta}>
              <Text style={styles.caseStatus}>{c.status}</Text>
              <Text style={styles.caseAmount}>₹{Number(c.claimed_amount).toLocaleString('en-IN')}</Text>
            </View>
          </Card.Content>
        </Card>
      ))}
      {(casesData?.results || []).length === 0 && (
        <Card style={styles.emptyCard}>
          <Card.Content>
            <Paragraph style={{ textAlign: 'center', color: '#6C757D' }}>
              No cases yet. Tap "Submit New Case" to begin.
            </Paragraph>
          </Card.Content>
        </Card>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FA' },
  heroCard: { margin: 16, backgroundColor: '#1F4E79' },
  heroTitle: { color: '#FFFFFF', fontSize: 20 },
  heroSubtitle: { color: '#FFFFFF', opacity: 0.9 },
  ctaButton: { backgroundColor: '#FFFFFF', marginTop: 12 },
  statsRow: { flexDirection: 'row', paddingHorizontal: 16, gap: 8 },
  statCard: { flex: 1, paddingVertical: 0 },
  statValue: { fontSize: 24, fontWeight: '700', textAlign: 'center', color: '#1F4E79' },
  statLabel: { fontSize: 11, textAlign: 'center', color: '#6C757D' },
  sectionTitle: { fontSize: 18, marginTop: 24, marginHorizontal: 16, marginBottom: 8, color: '#1F4E79' },
  caseCard: { marginHorizontal: 16, marginBottom: 8 },
  caseId: { fontSize: 12, color: '#6C757D', fontFamily: 'monospace' },
  caseTitle: { fontSize: 16, fontWeight: '600', marginTop: 4 },
  caseMeta: { flexDirection: 'row', justifyContent: 'space-between', marginTop: 8 },
  caseStatus: { fontSize: 12, color: '#6C757D' },
  caseAmount: { fontSize: 12, fontWeight: '600', color: '#1F4E79' },
  emptyCard: { margin: 16 },
});
