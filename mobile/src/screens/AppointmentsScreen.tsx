import React from 'react';
import { View, StyleSheet, FlatList } from 'react-native';
import { Card, Text, Button } from 'react-native-paper';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '../api/client';
import { useRoute } from '@react-navigation/native';

export default function AppointmentsScreen() {
  const route = useRoute<any>();
  const caseId = route.params?.caseId;
  const qc = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ['appointments', caseId],
    queryFn: () => api.client.get(caseId ? `/appointments/?case=${caseId}` : '/appointments/').then(r => r.data),
  });

  const subscribeMutation = useMutation({
    mutationFn: () => api.client.get('/appointments/ical/me/'),
    onSuccess: (r) => {
      alert(`Calendar subscription URL:\n${r.data.ical_url}\n\nAdd this to Google Calendar (Settings → Add calendar → From URL) or Apple Calendar.`);
    },
  });

  return (
    <View style={styles.container}>
      <Button mode="outlined" onPress={() => subscribeMutation.mutate()} loading={subscribeMutation.isPending} style={styles.subBtn}>
        Get Calendar Sync URL
      </Button>
      <FlatList
        data={data?.results || []}
        keyExtractor={(item) => String(item.id)}
        refreshing={isLoading}
        renderItem={({ item }) => (
          <Card style={styles.card}>
            <Card.Content>
              <Text style={styles.title}>{item.title}</Text>
              <Text style={styles.type}>{item.appointment_type}</Text>
              <Text style={styles.date}>{new Date(item.scheduled_at).toLocaleString('en-IN')}</Text>
              {item.location ? <Text style={styles.muted}>📍 {item.location}</Text> : null}
              {item.authority ? <Text style={styles.muted}>Authority: {item.authority}</Text> : null}
              <Text style={[styles.status, item.is_completed ? styles.completed : (item.scheduled_at > new Date().toISOString() ? styles.upcoming : styles.overdue)]}>
                {item.is_completed ? 'Completed' : (item.scheduled_at > new Date().toISOString() ? 'Upcoming' : 'Missed')}
              </Text>
            </Card.Content>
          </Card>
        )}
        ListEmptyComponent={<Card style={styles.empty}><Card.Content><Text style={{ textAlign: 'center', color: '#6C757D' }}>No appointments scheduled.</Text></Card.Content></Card>}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FA' },
  subBtn: { margin: 16 },
  card: { marginHorizontal: 16, marginVertical: 4 },
  title: { fontSize: 16, fontWeight: '600' },
  type: { fontSize: 11, color: '#1F4E79', marginTop: 2 },
  date: { fontSize: 13, marginTop: 4, color: '#1A2333' },
  muted: { fontSize: 12, color: '#6C757D', marginTop: 4 },
  status: { fontSize: 11, marginTop: 6, fontWeight: '600' },
  completed: { color: '#198754' },
  upcoming: { color: '#0D6EFD' },
  overdue: { color: '#DC3545' },
  empty: { margin: 16 },
});
