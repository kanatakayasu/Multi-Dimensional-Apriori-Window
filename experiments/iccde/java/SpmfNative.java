import ca.pfv.spmf.algorithms.episodes.emma.AlgoEMMA;
import ca.pfv.spmf.algorithms.episodes.poerm.AlgoPOERM;
import ca.pfv.spmf.algorithms.episodes.poerm.AlgoPOERMHeadFrequency;
import ca.pfv.spmf.algorithms.episodes.poerm.POERRule;
import java.io.BufferedWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

/** Native outputs only: no localization, role tagging, or ground-truth filtering. */
public final class SpmfNative {
    public static void main(String[] args) throws Exception {
        if (args.length != 6) {
            throw new IllegalArgumentException(
                    "METHOD INPUT OUTPUT MIN_SUPPORT MIN_CONFIDENCE MAX_LAG");
        }
        String method = args[0];
        int minSupport = Integer.parseInt(args[3]);
        double minConfidence = Double.parseDouble(args[4]);
        int maxLag = Integer.parseInt(args[5]);
        if (minSupport < 1 || maxLag < 1 || maxLag == Integer.MAX_VALUE
                || !Double.isFinite(minConfidence)
                || minConfidence <= 0 || minConfidence > 1) {
            throw new IllegalArgumentException("Invalid support, confidence, or lag");
        }
        if (method.equals("EMMA")) {
            new AlgoEMMA().runAlgorithm(args[1], args[2], minSupport, maxLag + 1, false);
            return; // Confidence is unused for EMMA.
        }
        List<POERRule> rules;
        if (method.equals("POERMH")) {
            AlgoPOERMHeadFrequency algorithm = new AlgoPOERMHeadFrequency();
            rules = algorithm.runAlgorithm(
                    args[1], minSupport, 1, 1, minConfidence, maxLag + 1, false);
            algorithm.writeRule2File(args[2]);
        } else if (method.equals("POERM")) {
            AlgoPOERM algorithm = new AlgoPOERM();
            rules = algorithm.runAlgorithm(
                    args[1], minSupport, 1, 1, minConfidence, maxLag, false);
            algorithm.writeRule2File(args[2]);
        } else {
            throw new IllegalArgumentException("Unknown method: " + method);
        }
        // Keep original writers unchanged. Their #SUP field stores antecedent counts;
        // save exact integer rule counts separately, without reconstructing from rounding.
        try (BufferedWriter out = Files.newBufferedWriter(
                Path.of(args[2] + ".counts.tsv"), StandardCharsets.UTF_8)) {
            out.write("left\tright\tantecedent_support\trule_support\n");
            for (POERRule rule : rules) {
                out.write(rule.getAntiEpisode() + "\t" + rule.getConseEpisode() + "\t"
                        + rule.getAntiCount() + "\t" + rule.getRuleCount() + "\n");
            }
        }
    }
}
