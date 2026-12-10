Gem::Specification.new do |s|
  s.name = 'openc3-cosmos-mathgraph'
  s.version = '0.1.0.pre.3'
  s.summary = 'Continuous evidence-backed assurance for COSMOS (evaluation)'
  s.description = 'Projects bounded, revision-pinned MathGraph assurance claims into separate synthetic and recorded COSMOS telemetry packets. No spacecraft command authority or mission-safety verdict.'
  s.authors = ['Metalogic Labs']
  s.homepage = 'https://github.com/metalogiclabs/mathgraph'
  s.licenses = ['MIT']
  s.metadata = {
    'openc3_store_title' => 'MathGraph Assurance',
    'openc3_store_keywords' => 'assurance, verification, evidence, requirements, telemetry',
    'openc3_store_access_type' => 'public',
    'openc3_cosmos_minimum_version' => '7.4.1',
    'openc3_store_image' => 'public/store_img.png'
  }
  s.files = Dir['plugin.txt', 'targets/**/*', 'tools/widgets/**/*', 'README.md', 'LICENSE.md', 'public/store_img.png'].select { |f| File.file?(f) && !f.include?('/__pycache__/') && !f.end_with?('.pyc') }.sort
end
