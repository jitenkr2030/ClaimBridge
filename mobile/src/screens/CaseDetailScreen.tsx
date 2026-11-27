import React from 'react';
import { View, StyleSheet, ScrollView } from 'react-native';
import { Card, Text, Title, Paragraph, Divider, List } from 'react-native-paper';
import { useQuery } from '@tanstack/react-query';
import api from '../api/client';
import { useRoute } from '@react-navigation/native';

export default function CaseDetailScreen() {
  const route = useRoute<any>();
  const id = route.params?.id;
  const { data: caseData } = useQuery({
    queryKey: ['case', id],
    queryFn: () => api.getCase(id).then(r => r.data),
    enabled: !!id,
  });
  const { data: timeline } = useQuery({
    queryKey: ['caseTimeline', id],
    queryFn: () => api.caseTimeline(id).then(r => r.data),
    enabled: !!id,
  });

  if (!caseData) return null;
  const c = caseData;

  return (
    <ScrollView style={styles.container}>
      <Card style={styles.headerCard}>
        <Card.Content>
          <Text style={styles.caseId}>{c.case_id}</Text>
          <Title style={styles.title}>{c.title}</Title>
          <View style={styles.statusRow}>
            <Text style={styles.statusBadge}>{c.status}</Text>
            <Text style={styles.priority}>{c.priority}</Text>
          </View>
        </Card.Content>
      </Card>

      <Card style={styles.sectionCard}>
        <Card.Content>
          <Title style={styles.sectionTitle}>Description</Title>
          <Paragraph>{c.description}</Paragraph>
        </Card.Content>
      </Card>

      <Card style={styles.sectionCard}>
        <Card.Content>
          <Title style={styles.sectionTitle}>Financials</Title>
          <View style={styles.finRow}>
            <Text style={styles.finLabel}>Claimed</Text>
            <Text style={styles.finValue}>₹{Number(c.claimed_amount).toLocaleString('en-IN')}</Text>
          </View>
          <View style={styles.finRow}>
            <Text style={styles.finLabel}>Recovered</Text>
            <Text style={styles.finValue}>₹{Number(c.recovered_amount).toLocaleString('en-IN')}</Text>
          </View>
          <View style={styles.finRow}>
            <Text style={styles.finLabel}>Outstanding</Text>
            <Text style={[styles.finValue, { color: '#DC3545' }]}>₹{Number(c.outstanding_amount).toLocaleString('en-IN')}</Text>
          </View>
        </Card.Content>
      </Card>

      <Card style={styles.sectionCard}>
        <Card.Content>
          <Title style={styles.sectionTitle}>Case Manager</Title>
          <Text>{c.assigned_case_manager_name || 'To be assigned'}</Text>
          <Text style={styles.muted}>Branch: {c.branch_name || '—'}</Text>
        </Card.Content>
      </Card>

      <Card style={styles.sectionCard}>
        <Card.Content>
          <Title style={styles.sectionTitle}>Timeline</Title>
          {(timeline || []).map((a: any, i: number) => (
            <View key={a.id || i} style={styles.timelineItem}>
              <Text style={styles.timelineDate}>{new Date(a.created_at).toLocaleString('en-IN')}</Text>
              <Text style={styles.timelineAction}>{a.action}</Text>
              <Text style={styles.timelineDesc}>{a.description}</Text>
              <Text style={styles.timelineActor}>by {a.actor_name}</Text>
            </View>
          ))}
          {(!timeline || timeline.length === 0) && (
            <Text style={styles.muted}>No activity recorded yet.</Text>
          )}
        </Card.Content>
      </Card>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FA' },
  headerCard: { margin: 16, backgroundColor: '#1F4E79' },
  caseId: { fontSize: 12, color: '#FFFFFF', opacity: 0.8, fontFamily: 'monospace' },
  title: { color: '#FFFFFF', fontSize: 18, marginTop: 4 },
  statusRow: { flexDirection: 'row', gap: 8, marginTop: 8 },
  statusBadge: { color: '#FFFFFF', backgroundColor: '#00000033', paddingHorizontal: 8, paddingVertical: 2, borderRadius: 4, fontSize: 12 },
  priority: { color: '#FFFFFF', opacity: 0.8, fontSize: 12, paddingHorizontal: 8 },
  sectionCard: { margin: 16, marginTop: 0, marginBottom: 16 },
  sectionTitle: { fontSize: 16, marginBottom: 8, color: '#1F4E79' },
  finRow: { flexDirection: 'row', justifyContent: 'space-between', paddingVertical: 4 },
  finLabel: { color: '#6C757D' },
  finValue: { fontWeight: '600' },
  muted: { color: '#6C757D', fontSize: 12, marginTop: 4 },
  timelineItem: { paddingVertical: 8, borderBottomWidth: 1, borderBottomColor: '#EEE' },
  timelineDate: { fontSize: 11, color: '#6C757D' },
  timelineAction: { fontSize: 13, fontWeight: '600', marginTop: 2, color: '#1F4E79' },
  timelineDesc: { fontSize: 12, marginTop: 2, color: '#1A2333' },
  timelineActor: { fontSize: 11, color: '#6C757D', marginTop: 2 },
});
