import React, { useState } from 'react';
import { View, StyleSheet, FlatList, RefreshControl, TouchableOpacity } from 'react-native';
import { Card, Text, Title, FAB, Button, TextInput, Modal, Portal } from 'react-native-paper';
import { useQuery, useMutation } from '@tanstack/react-query';
import api from '../api/client';
import { useNavigation } from '@react-navigation/native';

export default function CasesScreen() {
  const navigation = useNavigation<any>();
  const [showNew, setShowNew] = useState(false);

  const { data, refetch, isLoading } = useQuery({
    queryKey: ['cases'],
    queryFn: () => api.listCases().then(r => r.data),
  });

  return (
    <View style={styles.container}>
      <FlatList
        data={data?.results || []}
        keyExtractor={(item) => String(item.id)}
        refreshControl={<RefreshControl refreshing={isLoading} onRefresh={refetch} />}
        renderItem={({ item }) => (
          <TouchableOpacity onPress={() => navigation.navigate('CaseDetail', { id: item.id })}>
            <Card style={styles.card}>
              <Card.Content>
                <Text style={styles.caseId}>{item.case_id}</Text>
                <Text style={styles.title}>{item.title}</Text>
                <View style={styles.meta}>
                  <Text style={styles.status}>{item.status}</Text>
                  <Text style={styles.amount}>₹{Number(item.claimed_amount).toLocaleString('en-IN')}</Text>
                </View>
                <Text style={styles.service}>{item.service_category_name}</Text>
              </Card.Content>
            </Card>
          </TouchableOpacity>
        )}
        ListEmptyComponent={
          <Card style={styles.empty}>
            <Card.Content>
              <Text style={{ textAlign: 'center', color: '#6C757D' }}>No cases yet.</Text>
              <Button mode="contained" onPress={() => setShowNew(true)} style={{ marginTop: 12, backgroundColor: '#1F4E79' }}>
                Submit Your First Case
              </Button>
            </Card.Content>
          </Card>
        }
      />
      <FAB icon="plus" style={styles.fab} onPress={() => setShowNew(true)} color="#FFFFFF" />
      <NewCaseModal visible={showNew} onClose={() => setShowNew(false)} onCreated={(id) => {
        setShowNew(false);
        navigation.navigate('CaseDetail', { id });
      }} />
    </View>
  );
}

function NewCaseModal({ visible, onClose, onCreated }: { visible: boolean; onClose: () => void; onCreated: (id: number) => void }) {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [amount, setAmount] = useState('');
  const [institution, setInstitution] = useState('');
  const [categoryId, setCategoryId] = useState<number | null>(null);
  const [showCats, setShowCats] = useState(false);

  const { data: cats } = useQuery({
    queryKey: ['serviceCats'],
    queryFn: () => api.listServices().then(r => r.data),
  });

  const mutation = useMutation({
    mutationFn: (data: any) => api.createCase(data),
    onSuccess: (r) => onCreated(r.data.id),
    onError: (e: any) => alert(e?.response?.data?.detail || 'Failed to submit case'),
  });

  const submit = () => {
    if (!title || !description || !categoryId) {
      alert('Please fill title, description, and select service');
      return;
    }
    mutation.mutate({
      title, description,
      service_category: categoryId,
      claimed_amount: parseFloat(amount) || 0,
      institution: institution || '',
      priority: 'normal',
    });
  };

  return (
    <Portal>
      <Modal visible={visible} onDismiss={onClose} contentContainerStyle={styles.modal}>
        <Title>Submit New Case</Title>
        <Button mode="outlined" onPress={() => setShowCats(true)} style={styles.input}>
          {categoryId ? (cats?.results || cats)?.find((c: any) => c.id === categoryId)?.name : 'Select Service Category'}
        </Button>
        <TextInput style={styles.input} label="Title" value={title} onChangeText={setTitle} />
        <TextInput style={[styles.input, { minHeight: 100 }]} label="Description" value={description} onChangeText={setDescription} multiline />
        <TextInput style={styles.input} label="Claimed Amount ₹" value={amount} onChangeText={setAmount} keyboardType="numeric" />
        <TextInput style={styles.input} label="Institution (optional)" value={institution} onChangeText={setInstitution} />
        <View style={{ flexDirection: 'row', justifyContent: 'flex-end', marginTop: 12 }}>
          <Button onPress={onClose}>Cancel</Button>
          <Button mode="contained" onPress={submit} loading={mutation.isPending} style={{ backgroundColor: '#1F4E79' }}>Submit</Button>
        </View>
      </Modal>
      <Portal>
        <Modal visible={showCats} onDismiss={() => setShowCats(false)} contentContainerStyle={styles.modal}>
          <Title>Select Service</Title>
          <FlatList
            data={cats?.results || cats || []}
            keyExtractor={(item: any) => String(item.id)}
            renderItem={({ item }: any) => (
              <TouchableOpacity onPress={() => { setCategoryId(item.id); setShowCats(false); }}>
                <Card style={{ marginBottom: 8 }}>
                  <Card.Content>
                    <Text style={{ fontSize: 12, color: '#6C757D' }}>{String(item.division_number).padStart(2, '0')}</Text>
                    <Text style={{ fontWeight: '600' }}>{item.name}</Text>
                    <Text style={{ fontSize: 12, color: '#6C757D' }}>{item.description}</Text>
                  </Card.Content>
                </Card>
              </TouchableOpacity>
            )}
          />
        </Modal>
      </Portal>
    </Portal>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FA' },
  card: { marginHorizontal: 16, marginVertical: 4 },
  caseId: { fontSize: 12, color: '#6C757D', fontFamily: 'monospace' },
  title: { fontSize: 16, fontWeight: '600', marginTop: 4 },
  meta: { flexDirection: 'row', justifyContent: 'space-between', marginTop: 8 },
  status: { fontSize: 12, color: '#6C757D' },
  amount: { fontSize: 12, fontWeight: '600', color: '#1F4E79' },
  service: { fontSize: 11, color: '#6C757D', marginTop: 4 },
  empty: { margin: 16, padding: 16 },
  fab: { position: 'absolute', margin: 16, right: 0, bottom: 0, backgroundColor: '#1F4E79' },
  modal: { backgroundColor: 'white', padding: 20, margin: 20, borderRadius: 8, maxHeight: '90%' },
  input: { marginBottom: 8 },
});
