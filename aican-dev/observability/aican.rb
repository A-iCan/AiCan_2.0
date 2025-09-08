class Aican < Formula
  desc "AiCan Terminal Automation Framework"
  homepage "https://github.com/aican/framework"
  version "1.0.0"
  license "MIT"

  url "https://github.com/aican/framework/archive/v1.0.0.tar.gz"
  sha256 "abc123def456..."  # Replace with actual SHA256

  depends_on "python@3.11"

  def install
    bin.install "aican_framework.py" => "aican"
    libexec.install Dir["framework"]
    libexec.install Dir["*.py"]

    # Create wrapper script
    (bin/"aican").write <<~EOS
      #!/bin/bash
      export PYTHONPATH="#{libexec}:$PYTHONPATH"
      exec "#{Formula["python@3.11"].opt_bin}/python3" "#{libexec}/aican_framework.py" "$@"
    EOS
  end

  service do
    run [opt_bin/"aican", "daemon"]
    keep_alive true
    log_path var/"log/aican.log"
    error_log_path var/"log/aican.error.log"
  end

  test do
    system "#{bin}/aican", "--version"
    system "#{bin}/aican", "status"
  end
end
