import React from 'react';
import { View, StyleSheet, FlatList } from 'react-native';
import { Card, Text } from 'react-native-paper';
import { useQuery } from '@tanstack/react-query';
import api from '../api/client';

export default function RecoveryScreen() {
  const { data, isLoading } = useQuery({
    queryKey: ['recoveries'],
    queryFn: () => api.client.get('/recovery/transactions/').then(r => r.data),
  });

  const totalRecovered = (data?.results || []).reduce((sum: number, r: any) => sum + Number(r.amount), 0);

  return (
    <View style={styles.container}>
      <Card style={styles.summaryCard}>
        <Card.Content>
          <Text style={styles.summaryLabel}>Total Recovered</Text>
          <Text style={styles.summaryAmount}>₹{totalRecovered.toLocaleString('en-IN')}</Text>
        </Card.Content>
      </Card>
      <FlatList
        data={data?.results || []}
        keyExtractor={(item) => String(item.id)}
        refreshing={isLoading}
        renderItem={({ item }) => (
          <Card style={styles.card}>
            <Card.Content>
              <View style={styles.row}>
                <Text style={styles.amount}>₹{Number(item.amount).toLocaleString('en-IN')}</Text>
                <Text style={styles.date}>{new Date(item.recovery_date).toLocaleDateString('en-IN')}</Text>
              </View>
              <Text style={styles.from}>From: {item.recovered_from}</Text>
              <Text style={styles.method}>{item.method}</Text>
              {item.reference_number ? <Text style={styles.muted}>Ref: {item.reference_number}</Text> : null}
              {item.is_partial ? <Text style={styles.partial}>Partial recovery (instalment {item.instalment_number})</Text> : null}
            </Card.Content>
          </Card>
        )}
        ListEmptyComponent={<Card style={styles.empty}><Card.Content><Text style={{ textAlign: 'center', color: '#6C757D' }}>No recoveries recorded yet.</Text></Card.Content></Card>}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FA' },
  summaryCard: { margin: 16, backgroundColor: '#198754' },
  summaryLabel: { color: '#FFFFFF', fontSize: 14 },
  summaryAmount: { color: '#FFFFFF', fontSize: 28, fontWeight: '700' },
  card: { marginHorizontal: 16, marginVertical: 4 },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  amount: { fontSize: 18, fontWeight: '700', color: '#198754' },
  date: { fontSize: 12, color: '#6C757D' },
  from: { fontSize: 13, marginTop: 4 },
  method: { fontSize: 11, color: '#6C757D', marginTop: 2 },
  muted: { fontSize: 11, color: '#6C757D', marginTop: 2 },
  partial: { fontSize: 11, color: '#FD7E14', marginTop: 4, fontStyle: 'italic' },
  empty: { margin: 16 },
});
