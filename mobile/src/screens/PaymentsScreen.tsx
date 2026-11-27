import React from 'react';
import { View, StyleSheet, FlatList } from 'react-native';
import { Card, Text } from 'react-native-paper';
import { useQuery } from '@tanstack/react-query';
import api from '../api/client';

export default function PaymentsScreen() {
  const { data, isLoading } = useQuery({
    queryKey: ['payments'],
    queryFn: () => api.listPayments().then(r => r.data),
  });

  return (
    <View style={styles.container}>
      <FlatList
        data={data?.results || []}
        keyExtractor={(item) => String(item.id)}
        refreshing={isLoading}
        renderItem={({ item }) => (
          <Card style={styles.card}>
            <Card.Content>
              <View style={styles.row}>
                <Text style={styles.paymentId}>{item.payment_id}</Text>
                <Text style={styles.amount}>₹{Number(item.amount).toLocaleString('en-IN')}</Text>
              </View>
              <View style={styles.row}>
                <Text style={styles.status}>{item.status}</Text>
                <Text style={styles.muted}>{item.payment_method || '—'}</Text>
              </View>
              <Text style={styles.muted}>{new Date(item.initiated_at).toLocaleString('en-IN')}</Text>
            </Card.Content>
          </Card>
        )}
        ListEmptyComponent={
          <Card style={styles.empty}>
            <Card.Content>
              <Text style={{ textAlign: 'center', color: '#6C757D' }}>No payments yet.</Text>
            </Card.Content>
          </Card>
        }
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FA' },
  card: { marginHorizontal: 16, marginVertical: 4 },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  paymentId: { fontSize: 12, fontFamily: 'monospace', color: '#6C757D' },
  amount: { fontSize: 16, fontWeight: '700', color: '#1F4E79' },
  status: { fontSize: 12, color: '#198754' },
  muted: { fontSize: 12, color: '#6C757D' },
  empty: { margin: 16 },
});
