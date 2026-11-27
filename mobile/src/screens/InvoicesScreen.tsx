import React from 'react';
import { View, StyleSheet, FlatList } from 'react-native';
import { Card, Text } from 'react-native-paper';
import { useQuery } from '@tanstack/react-query';
import api from '../api/client';

export default function InvoicesScreen() {
  const { data, isLoading } = useQuery({
    queryKey: ['invoices'],
    queryFn: () => api.client.get('/billing/invoices/').then(r => r.data),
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
                <Text style={styles.invoiceNo}>{item.invoice_number}</Text>
                <Text style={styles.amount}>₹{Number(item.total_amount).toLocaleString('en-IN')}</Text>
              </View>
              <View style={styles.row}>
                <Text style={styles.type}>{item.invoice_type}</Text>
                <Text style={styles.status}>{item.status}</Text>
              </View>
              <Text style={styles.muted}>Due: {item.due_at ? new Date(item.due_at).toLocaleDateString('en-IN') : '—'}</Text>
            </Card.Content>
          </Card>
        )}
        ListEmptyComponent={<Card style={styles.empty}><Card.Content><Text style={{ textAlign: 'center', color: '#6C757D' }}>No invoices yet.</Text></Card.Content></Card>}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FA' },
  card: { marginHorizontal: 16, marginVertical: 4 },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  invoiceNo: { fontSize: 12, fontFamily: 'monospace', color: '#6C757D' },
  amount: { fontSize: 16, fontWeight: '700', color: '#1F4E79' },
  type: { fontSize: 12, color: '#6C757D' },
  status: { fontSize: 12, color: '#198754', fontWeight: '600' },
  muted: { fontSize: 12, color: '#6C757D', marginTop: 4 },
  empty: { margin: 16 },
});
