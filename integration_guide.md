# React Native Integration Guide

This guide explains how to integrate the Data Engineering results (Health Scores & Detailed Recommendations) into your React Native app using the new REST API.

## 1. Start the API Server

The ETL pipeline now feeds a local API server. You need to run this server to make the data accessible to your mobile app.

**Run in Terminal:**
```bash
pip install fastapi uvicorn
python api.py
```
*Port: 8000*

## 2. API Endpoint

**GET** `http://<YOUR_PC_IP>:8000/health-report`

**Response Format (JSON):**
```json
[
  {
    "sensor_id": 14,
    "sensor_name": "Heladera Vacunas",
    "month": "2025-12",
    "health_score": 45,
    "recommendation": "Falla Crítica de Equipo",
    "explanation": "El 12.5% de las lecturas están fuera de rango. Esto indica que el equipo de refrigeración no logra mantener la temperatura...",
    "metrics": {
      "avg_value": 5.2,
      "offline_pct": 0.0,
      "out_of_range_pct": 12.5
    }
  },
  ...
]
```

## 3. React Native Implementation

Use `fetch` to get the data. Note that Android Emulator cannot access `localhost` directly; use `10.0.2.2` or your machine's LAN IP.

### Example Component (SensorHealthCard.js)

```javascript
import React, { useEffect, useState } from 'react';
import { View, Text, FlatList, StyleSheet } from 'react-native';

const API_URL = "http://10.0.2.2:8000/health-report"; // Emulator IP

export default function HealthDashboard() {
  const [data, setData] = useState([]);

  useEffect(() => {
    fetch(API_URL)
      .then((response) => response.json())
      .then((json) => setData(json))
      .catch((error) => console.error(error));
  }, []);

  const renderItem = ({ item }) => (
    <View style={styles.card}>
      <View style={styles.header}>
        <Text style={styles.title}>{item.sensor_name}</Text>
        <Text style={[styles.score, { color: item.health_score < 60 ? 'red' : 'green' }]}>
          {item.health_score}/100
        </Text>
      </View>
      
      <Text style={styles.rec}>{item.recommendation}</Text>
      
      {/* Detailed Explanation */}
      <Text style={styles.explanation}>
        {item.explanation}
      </Text>
    </View>
  );

  return (
    <FlatList
      data={data}
      renderItem={renderItem}
      keyExtractor={(item) => item.sensor_id.toString()}
      contentContainerStyle={{ padding: 10 }}
    />
  );
}

const styles = StyleSheet.create({
  card: { backgroundColor: 'white', padding: 15, marginBottom: 10, borderRadius: 8, elevation: 3 },
  header: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: 5 },
  title: { fontSize: 18, fontWeight: 'bold' },
  score: { fontSize: 18, fontWeight: 'bold' },
  rec: { fontSize: 16, color: '#333', fontWeight: '600', marginBottom: 5 },
  explanation: { fontSize: 14, color: '#666', fontStyle: 'italic' }
});
```
