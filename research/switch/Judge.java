import java.io.*;
import java.nio.file.*;
import java.util.*;
import javax.xml.parsers.*;
import org.xml.sax.*;
import org.xml.sax.helpers.DefaultHandler;

class Judge extends DefaultHandler {
    byte[] source;
    boolean ok;
    Set<String> diagnostics=new TreeSet<>();
    public InputSource resolveEntity(String pub,String sys) throws SAXException {
        if(!"urn:original".equals(sys)) throw new SAXException("unexpected reference");
        return new InputSource(new ByteArrayInputStream(source));
    }
    public void error(SAXParseException e) throws SAXException {
        String msg=e.getMessage();
        if(msg.startsWith("Attribute ") && (msg.contains("is required") || msg.contains("must be declared") || msg.contains("fixed"))) return;
        if (msg.startsWith("The content of element type ") || msg.contains("must be declared EMPTY") || msg.startsWith("Element type ") && msg.contains("must be empty")) ok=false;
        else throw e;
    }
    public void fatalError(SAXParseException e) throws SAXException {throw e;}
    public static void main(String[] args) throws Exception {
        Locale.setDefault(Locale.US);
        Judge h=new Judge();
        h.source=Files.readAllBytes(Path.of(args[0]));
        SAXParserFactory f=SAXParserFactory.newInstance();
        f.setValidating(true);
        XMLReader reader=f.newSAXParser().getXMLReader();
        reader.setFeature("http://apache.org/xml/features/continue-after-fatal-error",false);
        reader.setEntityResolver(h);
        reader.setErrorHandler(h);
        reader.setContentHandler(h);
        BufferedReader in=new BufferedReader(new InputStreamReader(System.in));
        String line;
        while((line=in.readLine())!=null){
            String[] fields=line.split(" ",2);
            h.ok=true;
            reader.parse(new InputSource(new StringReader("<!DOCTYPE "+fields[0]+" SYSTEM 'urn:original'>"+fields[1])));
            System.out.println(h.ok?1:0);
        }
        System.err.println(h.diagnostics);
    }
}
