Gem::Specification.new do |s|
  s.name = 'openc3-cosmos-mathgraph'
  s.version = '0.1.0.pre.1'
  s.summary = 'Read-only MathGraph assurance telemetry prototype'
  s.authors = ['Metalogic Labs']
  s.homepage = 'https://github.com/metalogiclabs/mathgraph'
  s.files = Dir['plugin.txt', 'targets/**/*', 'README.md'].select { |f| File.file?(f) && !f.include?('/__pycache__/') && !f.end_with?('.pyc') }.sort
end
