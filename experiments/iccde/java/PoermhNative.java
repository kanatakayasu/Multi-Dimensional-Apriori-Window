import ca.pfv.spmf.algorithms.episodes.poerm.AlgoPOERMHeadFrequency;

/** Invoke the original algorithm and its standard writer, without localization. */
public final class PoermhNative {
    public static void main(String[] args) throws Exception {
        if (args.length != 6) {
            throw new IllegalArgumentException("INPUT OUTPUT MIN_SUPPORT X_SPAN Y_SPAN WINLEN");
        }
        AlgoPOERMHeadFrequency algorithm = new AlgoPOERMHeadFrequency();
        algorithm.runAlgorithm(args[0], Integer.parseInt(args[2]), Integer.parseInt(args[3]),
                Integer.parseInt(args[4]), 1.0, Integer.parseInt(args[5]), false);
        algorithm.writeRule2File(args[1]);
    }
}
