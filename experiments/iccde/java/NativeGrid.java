import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.io.BufferedWriter;

/** Invoke unchanged public entry points, with a new algorithm instance per row. */
public final class NativeGrid {
    public static void main(String[] args) throws Exception {
        if (args.length != 3) throw new IllegalArgumentException("ENTRY TSV COMPLETED_IDS");
        Method entry = Class.forName(args[0]).getMethod("main", String[].class);
        try (BufferedWriter completed = Files.newBufferedWriter(Path.of(args[2]))) {
            for (String line : Files.readAllLines(Path.of(args[1]))) {
                String[] fields = line.split("\t", -1);
                String[] parameters = java.util.Arrays.copyOfRange(fields, 1, fields.length);
                entry.invoke(null, (Object) parameters);
                completed.write(fields[0] + "\n");
                completed.flush();
            }
        }
    }
}
