"""
BioData Agent Demo - API配置管理模块
支持用户自定义配置DeepSeek API和Elsevier API
"""

import os
import json
from typing import Optional
from openai import OpenAI
from dataclasses import dataclass


# 默认API配置
DEFAULT_DEEPSEEK_API_KEY = ""  # 请配置您自己的API Key
DEFAULT_DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEFAULT_DEEPSEEK_MODEL = "deepseek-chat"

# Elsevier API配置 - 默认为空，用户需自行配置
DEFAULT_ELSEVIER_API_KEY = ""


@dataclass
class APIConfig:
    """API配置类"""
    api_key: str = DEFAULT_DEEPSEEK_API_KEY
    base_url: str = DEFAULT_DEEPSEEK_BASE_URL
    model: str = DEFAULT_DEEPSEEK_MODEL  # deepseek-chat 或 deepseek-reasoner
    elsevier_api_key: str = DEFAULT_ELSEVIER_API_KEY  # Elsevier/Scopus API Key
    
    def get_client(self) -> OpenAI:
        """获取OpenAI客户端"""
        return OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
    
    def validate(self) -> tuple[bool, str]:
        """验证API配置是否有效"""
        if not self.api_key or not self.api_key.startswith("sk-"):
            return False, "API Key格式不正确，应以'sk-'开头"
        
        if not self.base_url:
            return False, "Base URL不能为空"
        
        if self.model not in ["deepseek-chat", "deepseek-reasoner"]:
            return False, "模型必须是'deepseek-chat'或'deepseek-reasoner'"
        
        return True, "配置有效"
    
    def has_elsevier_key(self) -> bool:
        """检查是否配置了Elsevier API Key"""
        return bool(self.elsevier_api_key and len(self.elsevier_api_key) > 10)
    
    def test_connection(self) -> tuple[bool, str]:
        """测试API连接"""
        try:
            client = self.get_client()
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": "Hello, respond with 'OK' only."}
                ],
                max_tokens=10,
                temperature=0
            )
            if response.choices[0].message.content:
                return True, "连接成功！"
            return False, "响应为空"
        except Exception as e:
            return False, f"连接失败: {str(e)}"
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "api_key": self.api_key,
            "base_url": self.base_url,
            "model": self.model,
            "elsevier_api_key": self.elsevier_api_key
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'APIConfig':
        """从字典创建配置"""
        return cls(
            api_key=data.get("api_key", DEFAULT_DEEPSEEK_API_KEY),
            base_url=data.get("base_url", DEFAULT_DEEPSEEK_BASE_URL),
            model=data.get("model", DEFAULT_DEEPSEEK_MODEL),
            elsevier_api_key=data.get("elsevier_api_key", DEFAULT_ELSEVIER_API_KEY)
        )


class APIConfigManager:
    """API配置管理器"""
    
    def __init__(self, config_file: Optional[str] = None):
        self.config_file = config_file or os.path.join(
            os.path.dirname(__file__), 
            "user_api_config.json"
        )
        self._config: Optional[APIConfig] = None
    
    def load_config(self) -> APIConfig:
        """加载配置"""
        if self._config:
            return self._config
        
        # 尝试从文件加载
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self._config = APIConfig.from_dict(data)
                    return self._config
            except Exception:
                pass
        
        # 使用默认配置
        self._config = APIConfig()
        return self._config
    
    def save_config(self, config: APIConfig) -> bool:
        """保存配置"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config.to_dict(), f, ensure_ascii=False, indent=2)
            self._config = config
            return True
        except Exception:
            return False
    
    def reset_to_default(self) -> APIConfig:
        """重置为默认配置"""
        self._config = APIConfig()
        if os.path.exists(self.config_file):
            try:
                os.remove(self.config_file)
            except Exception:
                pass
        return self._config
    
    def get_client(self) -> OpenAI:
        """获取OpenAI客户端"""
        config = self.load_config()
        return config.get_client()
    
    def get_model(self) -> str:
        """获取当前模型名称"""
        config = self.load_config()
        return config.model


# 全局配置管理器实例
_config_manager: Optional[APIConfigManager] = None


def get_config_manager() -> APIConfigManager:
    """获取全局配置管理器"""
    global _config_manager
    if _config_manager is None:
        _config_manager = APIConfigManager()
    return _config_manager


def get_client() -> OpenAI:
    """便捷函数：获取OpenAI客户端"""
    return get_config_manager().get_client()


def get_model() -> str:
    """便捷函数：获取当前模型"""
    return get_config_manager().get_model()


def get_elsevier_api_key() -> str:
    """便捷函数：获取Elsevier API Key"""
    config = get_config_manager().load_config()
    return config.elsevier_api_key


def has_elsevier_api_key() -> bool:
    """便捷函数：检查是否配置了Elsevier API Key"""
    config = get_config_manager().load_config()
    return config.has_elsevier_key()
