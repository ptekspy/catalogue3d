require 'cgi'
require 'erb'
require 'json'
def h(value)
  CGI.escapeHTML(value.to_s)
end
product = JSON.parse(STDIN.read)
print ERB.new(File.read(File.join(__dir__, 'product.erb'))).result_with_hash(p: product)
