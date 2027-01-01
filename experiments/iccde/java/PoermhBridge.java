// Adapter only: SPMF's POERMH source is compiled without modification.
import ca.pfv.spmf.algorithms.episodes.poerm.AlgoPOERMHeadFrequency;
import ca.pfv.spmf.algorithms.episodes.poerm.POERRule;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

public final class PoermhBridge {
    private static String run(String[] args) throws Exception {
        if (args.length != 5) throw new IllegalArgumentException("INPUT THETA EFFECTIVE_MAX_LAG INCLUDE_ZERO OUTPUT");
        long start = System.nanoTime();
        int threshold = Integer.parseInt(args[1]);
        int maxLag = Integer.parseInt(args[2]);
        boolean tagged = Boolean.parseBoolean(args[3]);
        if (threshold < 1 || maxLag < 0) throw new IllegalArgumentException("invalid parameters");
        List<List<Long>> baskets = new ArrayList<>();
        TreeSet<Long> items = new TreeSet<>();
        Map<Long,Integer> frequencies = new HashMap<>();
        for (String line : Files.readAllLines(Path.of(args[0]))) {
            TreeSet<Long> basket = new TreeSet<>();
            if (!line.isBlank()) for (String word : line.trim().split("\\s+")) basket.add(Long.parseLong(word));
            baskets.add(new ArrayList<>(basket)); items.addAll(basket);
            for (long item : basket) frequencies.merge(item, 1, Integer::sum);
        }
        List<Long> dictionary = new ArrayList<>(items);
        Map<Long,Integer> ids = new HashMap<>();
        for (int i = 0; i < dictionary.size(); i++) ids.put(dictionary.get(i), i + 1);
        int n = dictionary.size();
        Path nativeInput = Path.of(args[4] + ".spmf-input");
        try (BufferedWriter out = Files.newBufferedWriter(nativeInput)) {
            for (int t = 0; t < baskets.size(); t++) {
                List<Long> basket = baskets.get(t);
                if (basket.isEmpty()) continue;
                for (int side = 0; side < (tagged ? 2 : 1); side++) {
                    StringJoiner row = new StringJoiner(" ");
                    for (long item : basket) row.add(Integer.toString(Math.addExact(ids.get(item), Math.multiplyExact(side,n))));
                    int timestamp = tagged ? Math.addExact(Math.multiplyExact(2,t), side+1) : Math.addExact(t,1);
                    out.write(row + "|" + timestamp + "\n");
                }
            }
        }
        // Every antecedent support A is bounded by the largest singleton support M.
        // A*c <= theta retains every rule with at least theta qualifying heads.
        // theta*c <= 1 also retains a single rare consequent shared by many heads.
        int maximum = frequencies.values().stream().mapToInt(Integer::intValue).max().orElse(1);
        double confidence = Math.nextDown(Math.min(1.0/threshold, (double)threshold/maximum));
        int winlen = tagged ? Math.addExact(Math.multiplyExact(2,maxLag),2) : Math.addExact(maxLag,1);
        long nativeStart = System.nanoTime();
        List<POERRule> rules;
        PrintStream originalOut = System.out;
        try (PrintStream discard = new PrintStream(OutputStream.nullOutputStream())) {
            // The distributed implementation prints "aaa" for item 14. Keep it off the protocol.
            System.setOut(discard);
            rules = new AlgoPOERMHeadFrequency().runAlgorithm(nativeInput.toString(), threshold, 1, 1, confidence, winlen, false);
        } finally { System.setOut(originalOut); }
        double nativeSeconds = (System.nanoTime()-nativeStart)/1e9;
        int candidates = 0;
        try (BufferedWriter out = Files.newBufferedWriter(Path.of(args[4]))) {
            for (POERRule rule : rules) {
                List<Integer> a = rule.getAntiEpisode(), b = rule.getConseEpisode();
                if (tagged && (a.stream().anyMatch(i -> i > n) || b.stream().anyMatch(i -> i <= n))) continue;
                // Native global head support safely upper-bounds every local count.
                if (rule.getRuleCount() < threshold) continue;
                List<Long> left = new ArrayList<>(), right = new ArrayList<>();
                for (int i : a) left.add(dictionary.get(i-1));
                for (int i : b) right.add(dictionary.get(i-1-(tagged?n:0)));
                out.write("{\"left\":" + left + ",\"right\":" + right + "}\n");
                candidates++;
            }
        }
        return "{\"native_seconds\":"+nativeSeconds+",\"bridge_seconds\":"+(System.nanoTime()-start)/1e9
            +",\"native_rules\":"+rules.size()+",\"candidates\":"+candidates+",\"confidence\":"+confidence
            +",\"max_singleton_support\":"+maximum+",\"tagged\":"+tagged+",\"winlen\":"+winlen+"}";
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 1 && args[0].equals("--server")) {
            try (BufferedReader in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8))) {
                String line;
                while ((line = in.readLine()) != null) {
                    System.out.println(run(line.split("\t", -1)));
                    System.out.flush();
                }
            }
        } else System.out.println(run(args));
    }
}
