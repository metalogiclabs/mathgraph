Gem::Specification.new do |s|
  s.name = 'openc3-cosmos-mathgraph'
  s.version = '0.1.0.pre.1'
  s.summary = 'Read-only MathGraph assurance telemetry prototype'
  s.description = 'Projects bounded, revision-pinned MathGraph assurance claims into separate synthetic and recorded COSMOS telemetry packets. No spacecraft command authority or mission-safety verdict.'
  s.authors = ['Metalogic Labs']
  s.homepage = 'https://github.com/metalogiclabs/mathgraph'
  s.files = Dir['plugin.txt', 'targets/**/*', 'README.md'].select { |f| File.file?(f) && !f.include?('/__pycache__/') && !f.end_with?('.pyc') }.sort
end
