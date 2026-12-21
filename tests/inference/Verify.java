import java.io.*;
import javax.xml.xpath.*;
import javax.xml.parsers.*;
import org.w3c.dom.*;
class Verify {
  public static void main(String[] args) throws Exception {
    Document doc=DocumentBuilderFactory.newInstance().newDocumentBuilder().newDocument();
    Element root=doc.createElement("test");
    doc.appendChild(root);
    XPathExpression norm=XPathFactory.newInstance().newXPath().compile("normalize-space(.)");
    BufferedReader in=new BufferedReader(new InputStreamReader(System.in));
    int count=0;
    for(String s;(s=in.readLine())!=null;){
      String[] pair=s.split(":",-1);
      root.setTextContent(pair[0]);
      if(!norm.evaluate(root).equals(pair[1])) throw new AssertionError(s);
      count++;
    }
    if(count!=28608) throw new AssertionError(count);
    System.out.println("JAXP verified "+count);
  }
}
