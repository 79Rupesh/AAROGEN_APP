// Offline TEST ONLY check. Uses the same aapt2-proto and protobuf-java as the Android build.
import com.android.aapt.Resources.XmlNode;
import java.io.InputStream;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.zip.ZipFile;

class Native001Bundle {
    public static void main(String[] args) throws Exception {
        if (args.length != 3) throw new IllegalArgumentException("Expected bundle, version name and version code");
        try (ZipFile zip = new ZipFile(Path.of(args[0]).toFile());
             InputStream manifest = zip.getInputStream(zip.getEntry("base/manifest/AndroidManifest.xml"))) {
            var element = XmlNode.parseFrom(manifest).getElement();
            var attributes = new HashMap<String,String>();
            for (var attribute : element.getAttributeList()) {
                String value = attribute.getValue();
                if (value.isEmpty() && attribute.hasCompiledItem()) {
                    var item = attribute.getCompiledItem();
                    if (item.hasPrim()) value = Integer.toString(item.getPrim().getIntDecimalValue());
                    else if (item.hasStr()) value = item.getStr().getValue();
                }
                attributes.put(attribute.getName(), value);
            }
            Set<String> architectures = zip.stream().map(e -> e.getName())
                .filter(n -> n.matches("base/lib/[^/]+/libapp[.]so"))
                .map(n -> n.split("/")[2]).collect(Collectors.toSet());
            String pkg = attributes.get("package");
            String name = attributes.get("versionName");
            String code = attributes.get("versionCode");
            System.out.printf("TEST ONLY AAB %s %s+%s %s%n", pkg, name, code, architectures);
            if (!"manifest".equals(element.getName()) || !"com.aarogen.health".equals(pkg)
                    || !args[1].equals(name) || !args[2].equals(code)
                    || !architectures.equals(Set.of("armeabi-v7a","arm64-v8a","x86_64"))) {
                throw new IllegalStateException("AAB manifest or architecture mismatch");
            }
        }
    }
}
