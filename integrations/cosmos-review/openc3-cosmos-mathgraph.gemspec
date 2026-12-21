Gem::Specification.new do |s|
  s.name = "openc3-cosmos-mathgraph"
  s.version = "0.1.0"
  s.authors = ["Metalogic Labs"]
  s.summary = "Compare CTRF reports and find missing or failing tests in COSMOS"
  s.description = "Review two test runs locally in Telemetry Viewer and export the differences. No external service required."
  s.homepage = "https://github.com/metalogiclabs/mathgraph"
  s.license = "MIT"
  s.files = Dir["targets/**/*", "tools/**/*", "public/*", "plugin.txt", "*.md"].select { |f| File.file?(f) }
  s.metadata = {"openc3_store_title"=>"MathGraph Test Review", "openc3_store_keywords"=>"test, CTRF, comparison, reports", "openc3_store_access_type"=>"public", "openc3_cosmos_minimum_version"=>"7.4.1", "openc3_store_image"=>"public/store_img.png"}
end
