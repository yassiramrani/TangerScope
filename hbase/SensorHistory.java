import java.io.*;
import java.util.*;
import org.apache.hadoop.hbase.*;
import org.apache.hadoop.hbase.client.*;
import org.apache.hadoop.hbase.util.Bytes;

public class SensorHistory {
    static final byte[] FAMILY = Bytes.toBytes("m"), VALUE = Bytes.toBytes("json");
    static final TableName NAME = TableName.valueOf("tangerscope_sensors");
    public static void main(String[] args) throws Exception {
        Map<String, String> expected = new TreeMap<>();
        Set<String> stations = new TreeSet<>();
        BufferedReader input = new BufferedReader(new InputStreamReader(System.in, "UTF-8"));
        for (String line; (line = input.readLine()) != null;) {
            String[] pair = line.split("\\t", 2);
            expected.put(pair[0], pair[1]);
            stations.add(pair[0].split("#")[0]);
        }
        if (expected.isEmpty()) throw new IOException("Aucune donnée");
        var config = HBaseConfiguration.create();
        config.setInt("hbase.client.retries.number", 12);
        try (Connection connection = ConnectionFactory.createConnection(config);
             Admin admin = connection.getAdmin()) {
            if (!admin.tableExists(NAME)) {
                admin.createTable(TableDescriptorBuilder.newBuilder(NAME)
                    .setColumnFamily(ColumnFamilyDescriptorBuilder.of(FAMILY)).build());
            }
            try (Table table = connection.getTable(NAME)) {
                List<Put> batch = new ArrayList<>();
                for (var entry : expected.entrySet()) {
                    batch.add(new Put(Bytes.toBytes(entry.getKey()))
                        .addColumn(FAMILY, VALUE, Bytes.toBytes(entry.getValue())));
                    if (batch.size() == 500) { table.put(batch); batch.clear(); }
                }
                if (!batch.isEmpty()) table.put(batch);
                int verified = 0;
                for (String station : stations) {
                    byte[] prefix = Bytes.toBytes(station + "#");
                    Scan scan = new Scan().setRowPrefixFilter(prefix).addColumn(FAMILY, VALUE);
                    int count = 0;
                    try (ResultScanner results = table.getScanner(scan)) {
                        for (Result row : results) {
                            String key = Bytes.toString(row.getRow());
                            String value = Bytes.toString(row.getValue(FAMILY, VALUE));
                            if (++count == 1) System.out.println("Dernière mesure " + station + " : " + value);
                            if (expected.containsKey(key)) {
                                if (!expected.get(key).equals(value)) throw new IOException(key);
                                verified++;
                            }
                        }
                    }
                    System.out.println(station + " : " + count + " mesures en historique");
                }
                if (verified != expected.size()) throw new IOException("Historique incomplet");
                System.out.println("HBase OK : " + verified + " mesures vérifiées");
            }
        }
    }
}
