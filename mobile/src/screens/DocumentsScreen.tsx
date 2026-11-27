import React, { useState } from 'react';
import { View, StyleSheet, FlatList, TouchableOpacity, Alert } from 'react-native';
import { Card, Text, Title, FAB, Button, Modal, Portal, TextInput } from 'react-native-paper';
import { useQuery, useMutation } from '@tanstack/react-query';
import api from '../api/client';
import * as DocumentPicker from 'expo-document-picker';

export default function DocumentsScreen() {
  const [showUpload, setShowUpload] = useState(false);

  const { data, refetch, isLoading } = useQuery({
    queryKey: ['documents'],
    queryFn: () => api.listDocuments().then(r => r.data),
  });

  return (
    <View style={styles.container}>
      <FlatList
        data={data?.results || []}
        keyExtractor={(item) => String(item.id)}
        refreshControl={<View />}
        refreshing={isLoading}
        onRefresh={refetch}
        renderItem={({ item }) => (
          <Card style={styles.card}>
            <Card.Content>
              <Text style={styles.title}>{item.title}</Text>
              <Text style={styles.type}>{item.document_type}</Text>
              <Text style={styles.muted}>Case: {item.case_id || '—'}</Text>
              <Text style={styles.status}>{item.verification_status}</Text>
            </Card.Content>
          </Card>
        )}
        ListEmptyComponent={
          <Card style={styles.empty}>
            <Card.Content>
              <Text style={{ textAlign: 'center', color: '#6C757D' }}>No documents uploaded.</Text>
            </Card.Content>
          </Card>
        }
      />
      <FAB icon="upload" style={styles.fab} onPress={() => setShowUpload(true)} color="#FFFFFF" />
      <UploadModal visible={showUpload} onClose={() => setShowUpload(false)} onUploaded={() => { setShowUpload(false); refetch(); }} />
    </View>
  );
}

function UploadModal({ visible, onClose, onUploaded }: { visible: boolean; onClose: () => void; onUploaded: () => void }) {
  const [docType, setDocType] = useState('kyc_pan');
  const [title, setTitle] = useState('');
  const [file, setFile] = useState<any>(null);
  const [uploading, setUploading] = useState(false);

  const pickFile = async () => {
    try {
      const result = await DocumentPicker.getDocumentAsync({ copyToCacheDirectory: true, type: '*/*' });
      if (!result.canceled && result.assets && result.assets.length > 0) {
        setFile(result.assets[0]);
      }
    } catch (e) {
      Alert.alert('Error', 'Could not pick file.');
    }
  };

  const upload = async () => {
    if (!title || !file) {
      Alert.alert('Missing', 'Please enter title and pick a file.');
      return;
    }
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append('document_type', docType);
      formData.append('title', title);
      formData.append('file', {
        uri: file.uri,
        name: file.name,
        type: file.mimeType || 'application/octet-stream',
      } as any);
      await api.uploadDocument(formData);
      Alert.alert('Success', 'Document uploaded.');
      onUploaded();
      setTitle('');
      setFile(null);
    } catch (e: any) {
      Alert.alert('Upload failed', e?.response?.data?.detail || e?.message || 'Please try again.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <Portal>
      <Modal visible={visible} onDismiss={onClose} contentContainerStyle={styles.modal}>
        <Title>Upload Document</Title>
        <Text style={styles.label}>Document Type</Text>
        <View style={styles.typeRow}>
          {[
            ['kyc_pan', 'PAN'],
            ['kyc_aadhaar', 'Aadhaar'],
            ['bank_statement', 'Bank Stmt'],
            ['salary_slip', 'Salary Slip'],
            ['invoice', 'Invoice'],
            ['other', 'Other'],
          ].map(([code, label]) => (
            <Button
              key={code}
              mode={docType === code ? 'contained' : 'outlined'}
              compact
              onPress={() => setDocType(code)}
              style={styles.typeBtn}
            >
              {label}
            </Button>
          ))}
        </View>
        <TextInput label="Title" value={title} onChangeText={setTitle} style={styles.input} />
        <Button mode="outlined" onPress={pickFile} style={styles.input}>
          {file ? file.name : 'Pick File (PDF/Image)'}
        </Button>
        <View style={{ flexDirection: 'row', justifyContent: 'flex-end', marginTop: 12 }}>
          <Button onPress={onClose}>Cancel</Button>
          <Button mode="contained" onPress={upload} loading={uploading} style={{ backgroundColor: '#1F4E79' }}>Upload</Button>
        </View>
      </Modal>
    </Portal>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FA' },
  card: { marginHorizontal: 16, marginVertical: 4 },
  title: { fontSize: 16, fontWeight: '600' },
  type: { fontSize: 12, color: '#1F4E79', marginTop: 4 },
  muted: { fontSize: 12, color: '#6C757D', marginTop: 4 },
  status: { fontSize: 12, color: '#6C757D', marginTop: 8 },
  empty: { margin: 16 },
  fab: { position: 'absolute', margin: 16, right: 0, bottom: 0, backgroundColor: '#1F4E79' },
  modal: { backgroundColor: 'white', padding: 20, margin: 20, borderRadius: 8 },
  label: { fontSize: 12, color: '#6C757D', marginTop: 8, marginBottom: 4 },
  typeRow: { flexDirection: 'row', flexWrap: 'wrap', marginBottom: 8 },
  typeBtn: { marginRight: 4, marginBottom: 4 },
  input: { marginBottom: 8 },
});
