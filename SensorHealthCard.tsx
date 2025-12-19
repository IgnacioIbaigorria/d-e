import React, { useEffect, useState } from 'react';
import { View, Text, StyleSheet, ActivityIndicator, TouchableOpacity, Modal, FlatList, Alert, Dimensions } from 'react-native';
import { useTheme } from '../app/(tabs)/screens/ThemeProvider';
import * as Linking from 'expo-linking';
import moment from 'moment-timezone';
import { LineChart } from 'react-native-chart-kit';

const API_URL = "http://192.168.1.4:8000/health-report";

interface SensorHealthCardProps {
    sensorName: string;
}

export default function SensorHealthCard({ sensorName }: SensorHealthCardProps) {
    const [history, setHistory] = useState<any[]>([]);
    const [analysis, setAnalysis] = useState<any>(null);
    // Inicializar con el mes actual en formato YYYY-MM
    const [selectedMonth, setSelectedMonth] = useState(moment().format("YYYY-MM"));
    const { theme } = useTheme();
    const [loading, setLoading] = useState(true);
    const [healthData, setHealthData] = useState<any>(null);
    const [isModalVisible, setModalVisible] = useState(false);

    // Generar lista de los últimos 12 meses para el selector
    const availableMonths = Array.from({ length: 12 }, (_, i) => {
        return moment().subtract(i, 'months').format("YYYY-MM");
    });

    useEffect(() => {
        let isMounted = true;
        fetch(API_URL)
            .then((response) => response.json())
            .then((json) => {
                if (!isMounted) return;
                if (Array.isArray(json)) {
                    const sensor = json.find((item: any) => item.sensor_name === sensorName);
                    setHealthData(sensor || null);
                } else if (json && json.sensor_name === sensorName) {
                    setHealthData(json);
                }
                setLoading(false);
            })
            .catch((error) => {
                console.error("SensorHealthCard fetch error:", error);
                if (isMounted) setLoading(false);
            });

        return () => { isMounted = false; };
    }, [sensorName]);

    // Fetch History & Analysis
    useEffect(() => {
        if (!healthData) return;
        const id = healthData.sensor_id;

        // History
        fetch(API_URL.replace("/health-report", `/history/${id}`))
            .then(res => res.json())
            .then(json => setHistory(json))
            .catch(err => console.error("History fetch error", err));

        // Yearly Analysis
        fetch(API_URL.replace("/health-report", `/analysis/yearly/${id}?year=2025`))
            .then(res => res.json())
            .then(json => setAnalysis(json))
            .catch(err => console.error("Analysis fetch error", err));
    }, [healthData]);

    if (loading) return <View style={{ padding: 10 }}><ActivityIndicator size="small" color={theme.colors.text} /></View>;
    if (!healthData) return null;

    const { health_score, recommendation, explanation } = healthData;
    const isGood = health_score >= 60;
    const screenWidth = Dimensions.get("window").width;

    // Filter history for Chart (Current Year only)
    const currentYear = moment().format('YYYY');
    const chartData = history.filter((h: any) => h.month.startsWith(currentYear));

    return (
        <View style={[styles.card, { backgroundColor: theme.colors.chartBackground, borderColor: theme.colors.border }]}>
            {/* Header */}
            <View style={styles.header}>
                <View>
                    <Text style={[styles.title, { color: theme.colors.text }]}>Salud del Sensor</Text>
                    <Text style={{ fontSize: 12, color: theme.colors.text }}>{sensorName}</Text>
                </View>
                <Text style={[styles.score, { color: isGood ? 'green' : 'red' }]}>
                    {health_score}/100
                </Text>
            </View>

            {/* Main Recommendation */}
            <Text style={[styles.rec, { color: theme.colors.text }]}>{recommendation}</Text>
            <Text style={[styles.explanation, { color: theme.colors.text || theme.colors.muted }]}>
                {explanation}
            </Text>

            <View style={styles.separator} />

            {/* Yearly Trend (Chart) */}
            <Text style={[styles.subtitle, { color: theme.colors.text }]}>Tendencia Anual ({currentYear}):</Text>
            {chartData.length > 0 ? (
                <View style={{ alignItems: 'center' }}>
                    <LineChart
                        data={{
                            labels: chartData.map((h: any) => moment(h.month).format("MMM")),
                            datasets: [
                                {
                                    data: chartData.map((h: any) => h.health_score)
                                }
                            ]
                        }}
                        width={screenWidth - 80} // Adjust for padding inside card
                        height={220}
                        yAxisLabel=""
                        yAxisSuffix=""
                        yAxisInterval={1}
                        chartConfig={{
                            backgroundColor: theme.colors.chartBackground,
                            backgroundGradientFrom: theme.colors.chartBackground,
                            backgroundGradientTo: theme.colors.chartBackground,
                            decimalPlaces: 0,
                            color: (opacity = 1) => theme.colors.primary || `rgba(26, 42, 124, ${opacity})`,
                            labelColor: (opacity = 1) => theme.colors.text,
                            style: {
                                borderRadius: 16
                            },
                            propsForDots: {
                                r: "4",
                                strokeWidth: "2",
                                stroke: theme.colors.warningText || "#ffa726"
                            }
                        }}
                        bezier
                        style={{
                            marginVertical: 8,
                            borderRadius: 16
                        }}
                    />
                </View>
            ) : (
                <Text style={{ color: theme.colors.muted, fontStyle: 'italic', marginVertical: 10 }}>
                    No hay datos históricos disponibles.
                </Text>
            )}

            <View style={styles.separator} />

            {/* Deep Analysis (New) */}
            {analysis && !analysis.error && (
                <View>
                    <Text style={[styles.subtitle, { color: theme.colors.text }]}>Análisis de Decisiones ({analysis.year}):</Text>
                    <Text style={{ color: theme.colors.text, marginBottom: 5 }}>
                        Promedio Anual: <Text style={{ fontWeight: 'bold' }}>{analysis.yearly_average.toFixed(1)}</Text>
                    </Text>
                    {analysis.monthly_breakdown.map((m: any, i: number) => (
                        <View key={i} style={{ marginBottom: 4, borderBottomWidth: 0.5, borderBottomColor: theme.colors.border, paddingBottom: 2 }}>
                            <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
                                <Text style={{ fontSize: 12, color: theme.colors.text }}>
                                    {moment(m.month).format("MM/YYYY")}: {m.avg_value.toFixed(1)}
                                </Text>
                                <Text style={{ fontSize: 12, fontStyle: 'italic', color: m.variation_pct > 10 ? 'red' : theme.colors.muted }}>
                                    {m.variation_pct > 0 ? '+' : ''}{m.variation_pct.toFixed(1)}% vs Año
                                </Text>
                            </View>

                            <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
                                <Text style={{ fontSize: 10, color: theme.colors.muted, flex: 1 }}>{m.insight}</Text>
                                <View style={{ flexDirection: 'row', gap: 5 }}>
                                    {m.alerts?.offline > 0 && (
                                        <Text style={{ fontSize: 10, color: theme.colors.error || 'red', fontWeight: 'bold' }}>
                                            ⚠️ {m.alerts.offline} Off
                                        </Text>
                                    )}
                                    {m.alerts?.range > 0 && (
                                        <Text style={{ fontSize: 10, color: theme.colors.warningText || 'orange', fontWeight: 'bold' }}>
                                            🌡️ {m.alerts.range} Rng
                                        </Text>
                                    )}
                                </View>
                            </View>
                        </View>
                    ))}
                    <View style={styles.separator} />
                </View>
            )}

            {/* PDF Report Section */}
            <Text style={[styles.subtitle, { color: theme.colors.text }]}>Reporte PDF:</Text>
            <View style={styles.actions}>
                <TouchableOpacity
                    style={[styles.selectorButton, { borderColor: theme.colors.border, backgroundColor: theme.colors.chartBackground }]}
                    onPress={() => setModalVisible(true)}
                >
                    <Text style={{ color: theme.colors.text }}>
                        Mes: {moment(selectedMonth).format("MM/YYYY")}
                    </Text>
                </TouchableOpacity>

                <TouchableOpacity
                    style={[styles.downloadButton, { backgroundColor: theme.colors.primary }]}
                    onPress={() => {
                        const url = API_URL.replace("/health-report", `/report/pdf?month=${selectedMonth}`);
                        Linking.openURL(url).catch(err => Alert.alert("Error", "No se pudo abrir el enlace"));
                    }}
                >
                    <Text style={{ color: theme.colors.buttonText || '#fff', fontWeight: 'bold' }}>
                        Descargar PDF
                    </Text>
                </TouchableOpacity>
            </View>

            {/* Modal Selector de Mes */}
            <Modal
                transparent={true}
                visible={isModalVisible}
                animationType="fade"
                onRequestClose={() => setModalVisible(false)}
            >
                <View style={styles.modalOverlay}>
                    <View style={[styles.modalContent, { backgroundColor: theme.colors.chartBackground, borderColor: theme.colors.border }]}>
                        <Text style={[styles.modalTitle, { color: theme.colors.text }]}>Seleccionar Mes</Text>
                        <FlatList
                            data={availableMonths}
                            keyExtractor={(item) => item}
                            renderItem={({ item }) => (
                                <TouchableOpacity
                                    style={[
                                        styles.monthItem,
                                        { backgroundColor: item === selectedMonth ? theme.colors.primary + '20' : 'transparent' }
                                    ]}
                                    onPress={() => {
                                        setSelectedMonth(item);
                                        setModalVisible(false);
                                    }}
                                >
                                    <Text style={{ color: theme.colors.text, fontSize: 16 }}>
                                        {moment(item).format("MMMM YYYY")}
                                    </Text>
                                </TouchableOpacity>
                            )}
                        />
                        <TouchableOpacity
                            style={[styles.closeButton, { backgroundColor: theme.colors.cancel || 'red' }]}
                            onPress={() => setModalVisible(false)}
                        >
                            <Text style={{ color: 'white', fontWeight: 'bold' }}>Cerrar</Text>
                        </TouchableOpacity>
                    </View>
                </View>
            </Modal>
        </View>
    );
}

const styles = StyleSheet.create({
    card: {
        padding: 15,
        marginBottom: 10,
        borderRadius: 8,
        elevation: 3,
        borderWidth: 1,
        marginHorizontal: 10,
        marginTop: 10
    },
    header: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: 10 },
    title: { fontSize: 18, fontWeight: 'bold' },
    score: { fontSize: 24, fontWeight: 'bold' },
    rec: { fontSize: 16, fontWeight: '600', marginBottom: 5 },
    explanation: { fontSize: 14, fontStyle: 'italic', marginBottom: 10 },
    separator: { height: 1, backgroundColor: '#ccc', marginVertical: 10 },
    subtitle: { fontSize: 14, fontWeight: 'bold', marginBottom: 5 },
    trendContainer: { flexDirection: 'row', flexWrap: 'wrap', gap: 5 },
    trendItem: { alignItems: 'center', marginRight: 8 },
    actions: { flexDirection: 'row', alignItems: 'center', gap: 10, marginTop: 5 },
    selectorButton: { padding: 8, borderWidth: 1, borderRadius: 5, minWidth: 120, alignItems: 'center' },
    downloadButton: { padding: 10, borderRadius: 5, alignItems: 'center' },
    modalOverlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.5)', justifyContent: 'center', alignItems: 'center' },
    modalContent: { width: '80%', maxHeight: '60%', padding: 20, borderRadius: 10, borderWidth: 1 },
    modalTitle: { fontSize: 18, fontWeight: 'bold', marginBottom: 15, textAlign: 'center' },
    monthItem: { padding: 15, borderBottomWidth: 0.5, borderBottomColor: '#ccc' },
    closeButton: { marginTop: 15, padding: 10, borderRadius: 5, alignItems: 'center' }
});